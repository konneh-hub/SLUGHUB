from decimal import Decimal, InvalidOperation
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from core.grading import GRADE_CHOICES, GRADE_POINTS, calculate_grade, calculate_weighted_score

class CourseResult(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft - Lecturer Input'),
        ('submitted', 'Submitted - HOD Review'),
        ('moderated', 'Moderated - Exam Officer Review'),
        ('dean_approved', 'Approved - Dean Verified'),
        ('approved', 'Approved - Exam Officer Verified'),
        ('validated', 'Validated - Final Check'),
        ('published', 'Published - Visible to Students'),
    ]
    
    # Status progression constants
    GRADING_EDITABLE_STATUSES = ['draft', 'submitted']
    GRADING_LOCKED_STATUSES = ['dean_approved', 'approved', 'moderated', 'validated', 'published']
    student = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='course_results')
    course = models.ForeignKey('academics.Course', on_delete=models.CASCADE, related_name='results')
    semester = models.ForeignKey('academics.Semester', on_delete=models.CASCADE, related_name='results')
    ca_score = models.DecimalField(max_digits=5, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(40)], help_text="Continuous Assessment (0-40)")
    exam_score = models.DecimalField(max_digits=5, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(60)], help_text="Exam Score (0-60)")
    total_score = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, help_text="Simple sum: CA + Exam (deprecated, use weighted_score)")
    weighted_score = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, help_text="Final score: CA 30% + Exam 70% (0-100)")
    grade = models.CharField(max_length=2, choices=GRADE_CHOICES, blank=True, null=True)
    grade_point = models.DecimalField(max_digits=3, decimal_places=1, blank=True, null=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='draft')
    
    # Workflow tracking
    entered_by = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='entered_results')
    submitted_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='submitted_results', help_text="HOD who submitted for review")
    dean_approved_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='dean_approved_results', help_text="Dean who approved")
    approved_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_results', help_text="Exam Officer who approved")
    published_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='published_results', help_text="Officer who published")
    moderated_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='moderated_results', help_text="Exam Officer who moderated")
    validated_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='validated_results', help_text="Exam Officer who validated")
    
    # Timestamp tracking
    entered_date = models.DateTimeField(auto_now_add=True)
    submitted_date = models.DateTimeField(null=True, blank=True)
    dean_approved_date = models.DateTimeField(null=True, blank=True)
    approved_date = models.DateTimeField(null=True, blank=True)
    published_date = models.DateTimeField(null=True, blank=True)
    moderated_date = models.DateTimeField(null=True, blank=True)
    validated_date = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        """
        Save method with validations to prevent editing after approval.
        
        Workflow Status Progression:
        1. draft (Lecturer input) - EDITABLE
        2. submitted (HOD review) - EDITABLE
        3. dean_approved (Dean verification) - LOCKED (grading frozen)
        4. approved (Exam Officer verification) - LOCKED
        5. moderated (Exam Officer review) - LOCKED
        6. validated (Final validation) - LOCKED
        7. published (visible to students) - LOCKED
        
        Once status reaches 'dean_approved', grades are permanently locked.
        """
        # Check if this is an existing record
        if self.pk:
            original = CourseResult.objects.get(pk=self.pk)
            
            # Prevent score edits if in locked status
            if original.status in self.GRADING_LOCKED_STATUSES:
                if (self.ca_score != original.ca_score or 
                    self.exam_score != original.exam_score):
                    raise ValidationError(
                        f"Grades are LOCKED. Cannot edit scores after '{original.get_status_display()}' stage. "
                        f"To modify grades, result must be in Draft or Submitted status."
                    )
        
        # Calculate scores only in editable stages
        if self.status in self.GRADING_EDITABLE_STATUSES:
            if self.ca_score is not None and self.exam_score is not None:
                try:
                    ca_score = Decimal(str(self.ca_score))
                    exam_score = Decimal(str(self.exam_score))
                except (InvalidOperation, TypeError):
                    raise ValidationError("Invalid score values provided.")

                # Calculate simple total for reference
                self.total_score = ca_score + exam_score
                
                # Get university for grading configuration
                university = None
                try:
                    university = self.course.department.faculty.university
                except Exception:
                    university = None
                
                # Calculate weighted score with university-specific rules
                self.weighted_score = calculate_weighted_score(
                    float(ca_score), 
                    float(exam_score),
                    university=university
                )
                
                # Assign grade and points based on weighted score
                if self.weighted_score is not None:
                    grade, grade_point = calculate_grade(float(self.weighted_score), university=university)
                    self.grade = grade
                    self.grade_point = grade_point
                else:
                    self.grade = None
                    self.grade_point = None
        
        super().save(*args, **kwargs)

    def get_score_details(self):
        """Get detailed score breakdown for display."""
        from core.grading import get_score_breakdown
        if self.ca_score is None or self.exam_score is None:
            return None
        return get_score_breakdown(float(self.weighted_score) if self.weighted_score else 0,
                                 float(self.ca_score), float(self.exam_score))

    def mark_submitted(self, submitter):
        """Mark result as submitted by HOD for approval."""
        from django.utils import timezone
        if self.status not in ['draft']:
            raise ValidationError(f"Cannot submit result in {self.status} status")
        self.status = 'submitted'
        self.submitted_by = submitter
        self.submitted_date = timezone.now()
        self.save()
    
    def mark_dean_approved(self, dean):
        """Mark result as approved by Dean."""
        from django.utils import timezone
        if self.status not in ['submitted']:
            raise ValidationError(f"Cannot get dean approval from {self.status} status. Must be submitted first.")
        self.status = 'dean_approved'
        self.dean_approved_by = dean
        self.dean_approved_date = timezone.now()
        self.save()
    
    def mark_approved(self, approver):
        """Mark result as approved by Exam Officer."""
        from django.utils import timezone
        if self.status not in ['submitted', 'dean_approved']:
            raise ValidationError(f"Cannot approve result in {self.status} status. Must be submitted or dean approved.")
        self.status = 'approved'
        self.approved_by = approver
        self.approved_date = timezone.now()
        self.save()
    
    def publish(self, publisher):
        """Publish result making it visible to students."""
        from django.utils import timezone
        if self.status not in ['approved']:
            raise ValidationError(f"Cannot publish result in {self.status} status. Must be approved first.")
        self.status = 'published'
        self.published_by = publisher
        self.published_date = timezone.now()
        self.save()
    
    def get_workflow_status(self):
        """
        Get detailed workflow status showing current stage and who approved at each stage.
        
        Returns detailed tracking information for:
        - Current status and stage
        - Edit capability (can_edit, is_locked)
        - Who submitted/approved at each stage
        - Timestamps for each workflow step
        """
        return {
            'current_status': self.status,
            'status_display': self.get_status_display(),
            'can_edit': self.status in self.GRADING_EDITABLE_STATUSES,
            'is_locked': self.status in self.GRADING_LOCKED_STATUSES,
            'grade_locked': self.status in self.GRADING_LOCKED_STATUSES,
            'workflow_stages': {
                'entered': {
                    'completed': True,
                    'by': self.entered_by.username if self.entered_by else None,
                    'date': self.entered_date,
                    'status': 'Draft - Lecturer Input',
                },
                'submitted': {
                    'completed': self.status in ['submitted', 'dean_approved', 'approved', 'published'],
                    'by': self.submitted_by.username if self.submitted_by else None,
                    'date': self.submitted_date,
                    'status': 'Submitted - HOD Review',
                },
                'dean_approved': {
                    'completed': self.status in ['dean_approved', 'approved', 'published'],
                    'by': self.dean_approved_by.username if self.dean_approved_by else None,
                    'date': self.dean_approved_date,
                    'status': 'Approved - Dean Verified',
                },
                'approved': {
                    'completed': self.status in ['approved', 'published'],
                    'by': self.approved_by.username if self.approved_by else None,
                    'date': self.approved_date,
                    'status': 'Approved - Exam Officer Verified',
                },
                'published': {
                    'completed': self.status == 'published',
                    'by': self.published_by.username if self.published_by else None,
                    'date': self.published_date,
                    'status': 'Published - Visible to Students',
                },
            },
            'message': self._get_status_message(),
        }
    
    def _get_status_message(self):
        """Generate status-specific message."""
        if self.status == 'draft':
            return "Scores can be edited. Submit when ready for HOD review."
        elif self.status == 'submitted':
            return "Scores can be edited. Awaiting Dean verification."
        elif self.status == 'dean_approved':
            return "Dean has approved. Awaiting Exam Officer final verification."
        elif self.status == 'approved':
            return "Exam Officer verified. Ready to publish to student."
        elif self.status == 'published':
            return "Published to student. Grades are locked and cannot be edited."
        return "Unknown status"
    
    @property
    def is_passing(self):
        """Check if result is a passing grade."""
        from core.grading import is_passing_grade
        return is_passing_grade(self.grade) if self.grade else False
    
    @property
    def grade_description(self):
        """Get human-friendly description of the grade."""
        from core.grading import get_grade_description
        return get_grade_description(self.grade) if self.grade else None

    def __str__(self):
        return f"{self.student.username} - {self.course.code} - {self.grade}"

    class Meta:
        unique_together = ['student', 'course', 'semester']
        ordering = ['-entered_date']

class SemesterResult(models.Model):
    student = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='semester_results')
    semester = models.ForeignKey('academics.Semester', on_delete=models.CASCADE, related_name='student_results')
    gpa = models.DecimalField(max_digits=4, decimal_places=2, blank=True, null=True)
    total_credits = models.IntegerField(default=0)
    calculated_date = models.DateTimeField(auto_now_add=True)

    def calculate_gpa(self):
        """
        Calculate GPA using formula: Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)
        Uses legacy method for backward compatibility.
        """
        results = CourseResult.objects.filter(student=self.student, semester=self.semester, status='published')
        if not results:
            return 0.0
        total_points = sum(result.grade_point * result.course.credit_units for result in results)
        total_credits = sum(result.course.credit_units for result in results)
        if total_credits == 0:
            return 0.0
        self.gpa = total_points / total_credits
        self.total_credits = total_credits
        self.save()
        return self.gpa
    
    def get_course_details(self):
        """Get detailed breakdown of courses in this semester."""
        results = CourseResult.objects.filter(
            student=self.student,
            semester=self.semester,
            status='published'
        ).select_related('course')
        
        courses = []
        for result in results:
            courses.append({
                'course_code': result.course.code,
                'course_title': result.course.title,
                'grade': result.grade,
                'grade_point': float(result.grade_point) if result.grade_point else None,
                'credit_units': result.course.credit_units,
                'weighted_score': float(result.weighted_score) if result.weighted_score else None,
                'ca_score': float(result.ca_score),
                'exam_score': float(result.exam_score),
            })
        return courses
    
    @property
    def passing_courses(self):
        """Count of passing courses."""
        from core.grading import is_passing_grade
        return CourseResult.objects.filter(
            student=self.student,
            semester=self.semester,
            status='published'
        ).exclude(grade='F').count()
    
    @property
    def failed_courses(self):
        """Count of failed courses."""
        return CourseResult.objects.filter(
            student=self.student,
            semester=self.semester,
            status='published',
            grade='F'
        ).count()

    def __str__(self):
        return f"{self.student.username} - {self.semester.name} - GPA: {self.gpa}"

    class Meta:
        unique_together = ['student', 'semester']
        ordering = ['-calculated_date']

class Transcript(models.Model):
    student = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='transcripts')
    generated_by = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='generated_transcripts')
    generated_date = models.DateTimeField(auto_now_add=True)
    is_official = models.BooleanField(default=False)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"Transcript for {self.student.username} - {self.generated_date.date()}"

    class Meta:
        ordering = ['-generated_date']

    def get_all_results(self):
        return CourseResult.objects.filter(student=self.student, status='published').order_by('semester__start_date', 'course__code')

    def get_semester_results(self):
        return SemesterResult.objects.filter(student=self.student).order_by('semester__start_date')
