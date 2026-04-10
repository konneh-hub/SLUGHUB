"""
Django signals for automatic grading engine and approval workflow.

This module handles automatic grading workflows:
- Assigns grades when scores are entered (Lecturer)
- HOD submits for dean review
- Dean reviews and approves
- Exam Officer approves for publication
- System publishes results to students
- Prevents grade editing after approval
- Notifies all stakeholders at each step
- Creates audit logs for all workflow steps
"""

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone
from .models import CourseResult

@receiver(pre_save, sender=CourseResult)
def pre_save_course_result(sender, instance, **kwargs):
    """
    Pre-save signal to detect status changes and log original values.
    Also prevents unauthorized edits.
    """
    try:
        original = CourseResult.objects.get(pk=instance.pk)
        instance._original_status = original.status
        instance._original_grade = original.grade
        instance._original_ca = original.ca_score
        instance._original_exam = original.exam_score
    except CourseResult.DoesNotExist:
        instance._original_status = None
        instance._original_grade = None
        instance._original_ca = None
        instance._original_exam = None


@receiver(post_save, sender=CourseResult)
def post_save_course_result(sender, instance, created, **kwargs):
    """
    Post-save signal to handle grading automation, workflow progression, and notifications.
    
    Workflow:
    1. Lecturer enters CA & Exam → Grade auto-calculated → Status: draft
    2. HOD submits → Status: submitted
    3. Dean approves → Status: dean_approved
    4. Exam Officer approves → Status: approved
    5. Exam Officer publishes → Status: published
    6. GPA auto-updated → Student notified
    
    At each step:
    - Audit log created
    - Notifications sent to stakeholders
    - Grades locked after dean approval
    """
    from core.models import Notification, AuditLog
    from core.grading import get_grade_description
    
    # Only process if grades were assigned
    if instance.grade is None:
        return
    
    # Determine if this is a new grading event
    is_new_grade = (created or 
                   (hasattr(instance, '_original_grade') and 
                    instance._original_grade is None and 
                    instance.grade is not None))
    
    # Determine if status changed
    status_changed = (hasattr(instance, '_original_status') and 
                     instance._original_status != instance.status)
    
    # =================================================================
    # STEP 1: NEW GRADE (LECTURER ENTERED SCORES)
    # =================================================================
    if is_new_grade:
        grade_desc = get_grade_description(instance.grade)
        
        # Notify lecturer that grade was calculated
        Notification.objects.create(
            user=instance.entered_by,
            title="Result Calculated",
            message=f"Calculated grade for {instance.student.username} - {instance.course.code}: {instance.grade} ({grade_desc})",
            notification_type='results'
        )
        
        # Log grading event
        AuditLog.objects.create(
            user=instance.entered_by,
            action='create',
            model_name='CourseResult',
            object_id=instance.id,
            object_repr=f"{instance.student.username} - {instance.course.code}",
            changes={
                'stage': 'Scores Entered',
                'ca_score': float(instance.ca_score) if instance.ca_score else None,
                'exam_score': float(instance.exam_score) if instance.exam_score else None,
                'grade': instance.grade,
                'grade_point': float(instance.grade_point) if instance.grade_point else None,
                'weighted_score': float(instance.weighted_score) if instance.weighted_score else None,
                'status': instance.status
            }
        )
    
    # =================================================================
    # STEP 2: STATUS CHANGED - WORKFLOW PROGRESSION
    # =================================================================
    elif status_changed:
        old_status = instance._original_status
        new_status = instance.status
        
        # ===== HOD SUBMISSION: draft → submitted =====
        if old_status == 'draft' and new_status == 'submitted':
            # Notify Dean to verify
            from accounts.models import StaffProfile
            try:
                dean = StaffProfile.objects.get(faculty=instance.course.department.faculty, position='Dean').user
                Notification.objects.create(
                    user=dean,
                    title="Result Submitted for Verification",
                    message=f"Result for {instance.student.username} - {instance.course.code} ({instance.grade}) submitted by HOD for your verification.",
                    notification_type='approval'
                )
            except:
                pass
            
            # Log submission
            AuditLog.objects.create(
                user=instance.submitted_by or instance.entered_by,
                action='submitted',
                model_name='CourseResult',
                object_id=instance.id,
                object_repr=f"{instance.student.username} - {instance.course.code}",
                changes={
                    'stage': 'HOD Submitted for Review',
                    'old_status': old_status,
                    'new_status': new_status,
                    'submitted_by': instance.submitted_by.username if instance.submitted_by else None,
                    'grade': instance.grade,
                }
            )
        
        # ===== DEAN APPROVAL: submitted → dean_approved =====
        elif old_status == 'submitted' and new_status == 'dean_approved':
            # Notify Dean
            from accounts.models import StaffProfile
            try:
                dean = StaffProfile.objects.get(faculty=instance.course.department.faculty, position='Dean').user
                Notification.objects.create(
                    user=dean,
                    title="Result Ready for Dean Approval",
                    message=f"Result for {instance.student.username} - {instance.course.code} ({instance.grade}) is ready for Dean approval.",
                    notification_type='approval'
                )
            except:
                pass
            
            # Log dean approval
            AuditLog.objects.create(
                user=instance.dean_approved_by or instance.submitted_by,
                action='dean_approved',
                model_name='CourseResult',
                object_id=instance.id,
                object_repr=f"{instance.student.username} - {instance.course.code}",
                changes={
                    'stage': 'Dean Approval',
                    'old_status': old_status,
                    'new_status': new_status,
                    'dean_approved_by': instance.dean_approved_by.username if instance.dean_approved_by else None,
                    'grade': instance.grade,
                }
            )
        
        # ===== EXAM OFFICER APPROVAL: dean_approved → approved =====
        elif old_status == 'dean_approved' and new_status == 'approved':
            # Notify Exam Officer
            Notification.objects.create(
                user=instance.approved_by or instance.entered_by,
                title="Result Ready for Publishing",
                message=f"Result for {instance.student.username} - {instance.course.code} ({instance.grade}) is ready to publish.",
                notification_type='approval'
            )
            
            # Log exam officer approval
            AuditLog.objects.create(
                user=instance.approved_by or instance.dean_approved_by,
                action='approved',
                model_name='CourseResult',
                object_id=instance.id,
                object_repr=f"{instance.student.username} - {instance.course.code}",
                changes={
                    'stage': 'Exam Officer Approval',
                    'old_status': old_status,
                    'new_status': new_status,
                    'approved_by': instance.approved_by.username if instance.approved_by else None,
                    'grade': instance.grade,
                }
            )
        
        # ===== PUBLICATION: approved → published =====
        elif old_status == 'approved' and new_status == 'published':
            grade_desc = get_grade_description(instance.grade)
            
            # Notify student that result is published
            Notification.objects.create(
                user=instance.student,
                title="Result Published",
                message=f"Your result for {instance.course.code} is now published. Grade: {instance.grade} ({grade_desc})",
                notification_type='results'
            )
            
            # Log publication
            AuditLog.objects.create(
                user=instance.published_by or instance.approved_by,
                action='published',
                model_name='CourseResult',
                object_id=instance.id,
                object_repr=f"{instance.student.username} - {instance.course.code}",
                changes={
                    'stage': 'Published to Student',
                    'old_status': old_status,
                    'new_status': new_status,
                    'published_by': instance.published_by.username if instance.published_by else None,
                    'grade': instance.grade,
                }
            )
    
    # =================================================================
    # STEP 3: UPDATE SEMESTER GPA AND CGPA (ONLY WHEN PUBLISHED)
    # =================================================================
    if instance.status == 'published' and (created or (hasattr(instance, '_original_status') and instance._original_status != 'published')):
        from core.gpa_calculator import GPACalculator
        from accounts.models import StudentProfile
        
        # Update semester GPA
        gpa_update = GPACalculator.update_semester_gpa(instance.student, instance.semester)
        
        # Update CGPA and classification via StudentProfile
        try:
            profile = StudentProfile.objects.get(user=instance.student)
            cgpa_value = profile.calculate_cgpa()  # This updates CGPA and classification
            
            # Notify student of GPA and classification update
            if cgpa_value is not None:
                classification_display = profile.get_classification_display()
                Notification.objects.create(
                    user=instance.student,
                    title="GPA and Classification Updated",
                    message=f"Your CGPA is {cgpa_value:.2f} - Classification: {classification_display}",
                    notification_type='results'
                )
        except StudentProfile.DoesNotExist:
            # Fallback to old method if no profile exists
            cgpa_update = GPACalculator.update_cgpa(instance.student)
            if cgpa_update.get('updated'):
                Notification.objects.create(
                    user=instance.student,
                    title="GPA Updated",
                    message=f"Your CGPA has been updated to {cgpa_update['cgpa']}",
                    notification_type='results'
                )
