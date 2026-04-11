from decimal import Decimal
from django.db import models
from django.contrib.auth.models import AbstractUser
from institutions.models import University
from core.grading import is_passing_grade, GRADE_POINTS

class Role(models.Model):
    ROLE_CHOICES = [
        ('system_admin', 'System Admin'),
        ('university_admin', 'University Admin'),
        ('exam_officer', 'Exam Officer'),
        ('dean', 'Dean'),
        ('hod', 'HOD'),
        ('lecturer', 'Lecturer'),
        ('student', 'Student'),
    ]
    name = models.CharField(max_length=20, choices=ROLE_CHOICES, unique=True)

    def __str__(self):
        return self.get_name_display()

class User(AbstractUser):
    roles = models.ManyToManyField(Role, blank=True)
    university = models.ForeignKey(University, on_delete=models.CASCADE, null=True, blank=True)
    is_registered = models.BooleanField(default=True)
    phone = models.CharField(max_length=15, blank=True, null=True)

    def has_role(self, role_name):
        return self.roles.filter(name=role_name).exists()

    @property
    def is_system_admin(self):
        return self.is_superuser or self.has_role('system_admin')

    def __str__(self):
        return self.username

class StaffProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    department = models.CharField(max_length=100, blank=True)
    position = models.CharField(max_length=100, blank=True)
    employee_id = models.CharField(max_length=20, unique=True)
    hire_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username} - Staff"

class StudentProfile(models.Model):
    CLASSIFICATION_CHOICES = [
        ('first_class', 'First Class'),
        ('second_class_upper', 'Second Class Upper'),
        ('second_class_lower', 'Second Class Lower'),
        ('third_class', 'Third Class'),
        ('fail', 'Fail'),
        ('incomplete', 'Incomplete'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    matric_number = models.CharField(max_length=20, unique=True)
    level = models.CharField(max_length=10, blank=True)  # e.g. 100, 200
    program = models.CharField(max_length=100, blank=True)
    enrollment_date = models.DateField(null=True, blank=True)
    cgpa = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    classification = models.CharField(
        max_length=20, 
        choices=CLASSIFICATION_CHOICES, 
        default='incomplete',
        help_text="Academic classification based on CGPA"
    )
    classification_date = models.DateTimeField(null=True, blank=True)

    # Document upload fields
    passport_photo = models.ImageField(upload_to='student_documents/passport_photos/', null=True, blank=True)
    birth_certificate = models.FileField(upload_to='student_documents/birth_certificates/', null=True, blank=True)
    academic_certificates = models.FileField(upload_to='student_documents/academic_certificates/', null=True, blank=True)

    def get_cgpa_classification(self, cgpa_value):
        """
        Get classification based on CGPA value using centralized validator.
        Supports university-specific classification ranges.
        
        Args:
            cgpa_value: CGPA value (float or None)
        
        Returns:
            str: Classification key
        """
        from core.grading import get_cgpa_classification
        return get_cgpa_classification(cgpa_value, university=self.user.university)
    
    @staticmethod
    def get_classification_ranges():
        """
        Get all CGPA classification ranges for display.
        
        Returns:
            dict: Classification ranges with labels
        """
        from core.gpa_calculator import GPAValidator
        return GPAValidator.CLASSIFICATION_RANGES
    
    def update_classification(self):
        """
        Update classification based on current CGPA.
        Called automatically after CGPA calculation.
        """
        from django.utils import timezone
        
        old_classification = self.classification
        new_classification = self.get_cgpa_classification(self.cgpa)
        
        if old_classification != new_classification:
            self.classification = new_classification
            self.classification_date = timezone.now()
            self.save(update_fields=['classification', 'classification_date'])
            
            # Log classification change
            from core.models import AuditLog
            AuditLog.objects.create(
                user=self.user,
                action='classification_updated',
                model_name='StudentProfile',
                object_id=self.user.id,
                object_repr=f"{self.user.username}",
                changes={
                    'old_classification': old_classification,
                    'new_classification': new_classification,
                    'cgpa': float(self.cgpa) if self.cgpa else None,
                }
            )
    
    def calculate_cgpa(self):
        """
        Calculate CGPA using credit-weighted formula and update classification.
        
        Formula: CGPA = Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)
        This replaces the old simple averaging method.
        """
        from core.gpa_calculator import GPACalculator
        
        # Use the credit-weighted CGPA calculation
        cgpa_data = GPACalculator.calculate_cgpa(self.user)
        
        old_cgpa = self.cgpa
        self.cgpa = Decimal(str(cgpa_data['cgpa'])) if cgpa_data['cgpa'] > 0 else None
        
        # Save CGPA first
        self.save(update_fields=['cgpa'])
        
        # Then update classification (this will save again if classification changes)
        self.update_classification()
        
        # Log CGPA change if it changed
        if old_cgpa != self.cgpa:
            from core.models import AuditLog
            AuditLog.objects.create(
                user=self.user,
                action='cgpa_calculated',
                model_name='StudentProfile',
                object_id=self.user.id,
                object_repr=f"{self.user.username}",
                changes={
                    'old_cgpa': float(old_cgpa) if old_cgpa else None,
                    'new_cgpa': float(self.cgpa) if self.cgpa else None,
                    'formula': 'CGPA = Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)',
                    'total_grade_points': cgpa_data['total_grade_points'],
                    'total_credits': cgpa_data['total_credits'],
                }
            )
        
        return self.cgpa
    
    def get_cgpa_breakdown(self):
        """Get detailed CGPA breakdown by semester."""
        from results.models import SemesterResult
        semesters = SemesterResult.objects.filter(
            student=self.user
        ).exclude(gpa__isnull=True).order_by('semester__start_date')
        
        breakdown = []
        for sem_result in semesters:
            breakdown.append({
                'semester': str(sem_result.semester),
                'gpa': float(sem_result.gpa) if sem_result.gpa else 0.0,
                'credits': sem_result.total_credits,
                'courses': sem_result.semester_results.filter(
                    status='published'
                ).count() if hasattr(sem_result, 'semester_results') else 0,
            })
        return breakdown
    
    def get_academic_standing(self):
        """
        Get comprehensive academic standing including CGPA and classification.
        
        Returns:
            dict: {
                'cgpa': float,
                'classification': str,
                'classification_display': str,
                'is_passing': bool,
                'status': str,
                'message': str,
            }
        """
        if self.cgpa is None:
            return {
                'cgpa': None,
                'classification': 'incomplete',
                'classification_display': 'Incomplete',
                'is_passing': False,
                'status': 'incomplete',
                'message': 'No grades recorded yet',
            }
        
        cgpa_val = float(self.cgpa)
        classification = self.classification
        classification_display = self.get_classification_display()
        
        # Determine if passing (not fail)
        is_passing = classification != 'fail'
        
        # Status message
        if classification == 'first_class':
            status = 'excellent'
            message = f"Excellent performance! CGPA: {cgpa_val:.2f}"
        elif classification == 'second_class_upper':
            status = 'very_good'
            message = f"Very good performance! CGPA: {cgpa_val:.2f}"
        elif classification == 'second_class_lower':
            status = 'good'
            message = f"Good performance! CGPA: {cgpa_val:.2f}"
        elif classification == 'third_class':
            status = 'satisfactory'
            message = f"Satisfactory performance. CGPA: {cgpa_val:.2f}"
        elif classification == 'fail':
            status = 'fail'
            message = f"Academic performance needs improvement. CGPA: {cgpa_val:.2f}"
        else:
            status = 'incomplete'
            message = 'Academic record incomplete'
        
        return {
            'cgpa': cgpa_val,
            'classification': classification,
            'classification_display': classification_display,
            'is_passing': is_passing,
            'status': status,
            'message': message,
        }

    def is_eligible_for_graduation(self, min_cgpa=2.0):
        from results.models import CourseResult
        if not self.cgpa or self.cgpa < min_cgpa:
            return False
        # Check if all required courses are passed (passing grades only)
        results = CourseResult.objects.filter(student=self.user, status='published')
        for result in results:
            if not is_passing_grade(result.grade):
                return False
        # Additional checks can be added here (e.g., minimum credits)
        return True

    def __str__(self):
        return f"{self.user.username} - Student"
