from django.db import models

class CourseRegistration(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    student = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='course_registrations')
    course = models.ForeignKey('academics.Course', on_delete=models.CASCADE, related_name='registrations')
    semester = models.ForeignKey('academics.Semester', on_delete=models.CASCADE, related_name='registrations')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    submitted_date = models.DateTimeField(auto_now_add=True)
    approved_date = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_registrations')
    rejection_reason = models.TextField(blank=True)

    def __str__(self):
        return f"{self.student.username} - {self.course.code} ({self.semester.name})"

    class Meta:
        unique_together = ['student', 'course', 'semester']
        ordering = ['-submitted_date']
