from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

class University(models.Model):
    name = models.CharField(max_length=200, unique=True)
    code = models.CharField(max_length=10, unique=True)  # e.g. UNI001
    address = models.TextField(blank=True)
    website = models.URLField(blank=True)
    established_year = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return self.name

class Faculty(models.Model):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=10)  # e.g. FAC001
    university = models.ForeignKey(University, on_delete=models.CASCADE, related_name='faculties')
    dean = models.OneToOneField('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='dean_faculty')

    class Meta:
        unique_together = ['code', 'university']

    def __str__(self):
        return f"{self.name} ({self.university.name})"

class Department(models.Model):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=10)  # e.g. DEP001
    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE, related_name='departments')
    hod = models.OneToOneField('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='hod_department')

    class Meta:
        unique_together = ['code', 'faculty']

    def __str__(self):
        return f"{self.name} ({self.faculty.name})"

class Program(models.Model):
    LEVEL_CHOICES = [
        ('undergraduate', 'Undergraduate'),
        ('postgraduate', 'Postgraduate'),
        ('diploma', 'Diploma'),
    ]
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=10)  # e.g. PRO001
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='programs')
    duration = models.IntegerField(help_text="Duration in years")
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES)

    class Meta:
        unique_together = ['code', 'department']

class UniversityGradingConfig(models.Model):
    """
    University-specific grading configuration.
    Allows universities to override default grading rules.
    If no config exists for a university, default global rules are used.
    """
    university = models.OneToOneField(University, on_delete=models.CASCADE, related_name='grading_config')

    # Custom grade scale (JSON format for flexibility)
    grade_scale = models.JSONField(
        null=True,
        blank=True,
        help_text="Custom grade scale in JSON format. If null, uses global default."
    )

    # Custom score weights
    ca_weight = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0.30,
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        help_text="Weight for Continuous Assessment (0.00-1.00)"
    )
    exam_weight = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0.70,
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        help_text="Weight for Exam Score (0.00-1.00)"
    )

    # Maximum scores
    ca_max_score = models.IntegerField(default=40, help_text="Maximum CA score")
    exam_max_score = models.IntegerField(default=60, help_text="Maximum exam score")

    # CGPA classification ranges (optional override)
    cgpa_classification_ranges = models.JSONField(
        null=True,
        blank=True,
        help_text="Custom CGPA classification ranges. If null, uses global default."
    )

    is_active = models.BooleanField(default=True)
    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Grading Config for {self.university.name}"

    def get_grade_scale(self):
        """Get grade scale, falling back to global default if not set."""
        if self.grade_scale:
            return self.grade_scale
        # Import here to avoid circular imports
        from core.grading import GRADE_SCALE
        return GRADE_SCALE

    def get_cgpa_classification_ranges(self):
        """Get CGPA classification ranges, falling back to global default if not set."""
        if self.cgpa_classification_ranges:
            return self.cgpa_classification_ranges
        # Import here to avoid circular imports
        from core.gpa_calculator import GPAValidator
        return GPAValidator.CLASSIFICATION_RANGES

    def clean(self):
        """Validate that CA and exam weights sum to 1.0"""
        from django.core.exceptions import ValidationError
        if (self.ca_weight + self.exam_weight) != 1.0:
            raise ValidationError(
                f'CA weight ({self.ca_weight}) + Exam weight ({self.exam_weight}) must equal 1.0'
            )

    def __str__(self):
        return f"{self.name} ({self.department.name})"
