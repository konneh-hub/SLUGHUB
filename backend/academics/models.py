from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from institutions.models import Department

class AcademicSession(models.Model):
    name = models.CharField(max_length=20, unique=True, help_text="e.g. 2023-2024")
    start_date = models.DateField()
    end_date = models.DateField()

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['-start_date']

class Semester(models.Model):
    SEMESTER_CHOICES = [
        ('fall', 'Fall'),
        ('spring', 'Spring'),
        ('summer', 'Summer'),
    ]
    name = models.CharField(max_length=50, help_text="e.g. Fall 2023")
    session = models.ForeignKey(AcademicSession, on_delete=models.CASCADE, related_name='semesters')
    semester_type = models.CharField(max_length=10, choices=SEMESTER_CHOICES)
    start_date = models.DateField()
    end_date = models.DateField()

    def __str__(self):
        return f"{self.name} ({self.session.name})"

    class Meta:
        unique_together = ['session', 'semester_type']
        ordering = ['start_date']

class Course(models.Model):
    """
    Course model representing courses offered by the institution.
    
    Credit units are mandatory for GPA calculation:
    - Every course MUST have credit units >= 1
    - Credit units directly impact GPA weighting
    - Formula: GPA = Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)
    - Courses with higher credits have higher GPA impact
    """
    code = models.CharField(max_length=10)
    title = models.CharField(max_length=200)
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='courses')
    credit_units = models.IntegerField(
        validators=[MinValueValidator(1, message="Credit units must be at least 1")],
        help_text="Credit units (minimum 1) - Used for GPA weighting: GPA = Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)"
    )
    level = models.IntegerField(help_text="Course level, e.g. 100, 200, 300")

    def clean(self):
        """
        Validate course data before saving.
        Ensures credit units are always valid for GPA calculations.
        """
        if self.credit_units is None:
            raise ValidationError(
                {'credit_units': 'Credit units are required and cannot be empty.'}
            )
        if self.credit_units < 1:
            raise ValidationError(
                {'credit_units': f'Credit units must be at least 1. Got: {self.credit_units}'}
            )
        if not isinstance(self.credit_units, int) or self.credit_units != abs(self.credit_units):
            raise ValidationError(
                {'credit_units': 'Credit units must be a positive integer.'}
            )

    def __str__(self):
        return f"{self.code} - {self.title} (Units: {self.credit_units})"

    class Meta:
        unique_together = ['code', 'department']
        ordering = ['level', 'code']

class CourseAllocation(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='allocations')
    lecturer = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='course_allocations')
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name='course_allocations')
    allocated_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.course.code} - {self.lecturer.username} ({self.semester.name})"

    class Meta:
        unique_together = ['course', 'lecturer', 'semester']  # Prevent duplicate allocations
        ordering = ['-allocated_date']

class Attendance(models.Model):
    STATUS_CHOICES = [
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late', 'Late'),
    ]
    student = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='attendances')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='attendances')
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name='attendances')
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    marked_by = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='marked_attendances')
    marked_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.username} - {self.course.code} ({self.date}) - {self.status}"

    class Meta:
        unique_together = ['student', 'course', 'date']
        ordering = ['-date', 'course__code']
