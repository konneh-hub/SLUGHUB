"""
Grading Engine Manager

This module provides a comprehensive grading engine that handles:
- Score calculation from CA and Exam
- Grade assignment based on standardized scale
- Automatic workflow management (submission → review → approval → publishing)
- Notifications and audit logging
"""

from decimal import Decimal
from django.utils import timezone
from core.grading import (
    calculate_weighted_score,
    calculate_grade,
    get_score_breakdown,
    is_passing_grade,
    SCORE_WEIGHTS,
    CA_MAX_SCORE,
    EXAM_MAX_SCORE,
)


class GradingEngine:
    """
    Main grading engine for processing course results.
    
    Provides methods for:
    - Calculating grades from raw scores
    - Managing result workflow
    - Generating reports
    """
    
    @staticmethod
    def calculate_grade_from_scores(ca_score, exam_score):
        """
        Calculate complete grade information from CA and exam scores.
        
        Args:
            ca_score (float): CA score (0-40)
            exam_score (float): Exam score (0-60)
        
        Returns:
            dict: {
                'weighted_score': float,
                'grade': str,
                'grade_point': float,
                'is_passing': bool,
                'description': str,
                'breakdown': dict
            }
        """
        from core.grading import get_grade_description
        
        # Calculate weighted score
        weighted_score = calculate_weighted_score(ca_score, exam_score)
        
        if weighted_score is None:
            return None
        
        # Get grade and points
        grade, grade_point = calculate_grade(weighted_score)
        
        # Get additional info
        passing = is_passing_grade(grade)
        description = get_grade_description(grade)
        breakdown = get_score_breakdown(weighted_score, ca_score, exam_score)
        
        return {
            'weighted_score': weighted_score,
            'grade': grade,
            'grade_point': grade_point,
            'is_passing': passing,
            'description': description,
            'breakdown': breakdown,
        }
    
    @staticmethod
    def process_result_submission(result, submitted_by):
        """
        Process a result when submitted by lecturer.
        
        Args:
            result: CourseResult instance
            submitted_by: User submitting the result
        
        Returns:
            dict: Result status with validation messages
        """
        if result.ca_score is None or result.exam_score is None:
            return {
                'success': False,
                'message': 'CA and Exam scores are required',
                'result': result
            }
        
        # Calculate grade (happens in save, but we can verify here)
        result.entered_by = submitted_by
        result.status = 'draft'
        result.save()
        
        return {
            'success': True,
            'message': f'Result submitted. Grade: {result.grade} ({result.grade_point})',
            'result': result,
            'grade_info': {
                'grade': result.grade,
                'grade_point': float(result.grade_point) if result.grade_point else None,
                'weighted_score': float(result.weighted_score) if result.weighted_score else None,
            }
        }
    
    @staticmethod
    def process_result_submission(result, submitted_by, notes=''):
        """
        Process result submission by HOD.
        
        Args:
            result: CourseResult instance
            submitted_by: HOD user
            notes: Optional submission notes
        
        Returns:
            dict: Submission status
        """
        result.mark_submitted(submitted_by)
        
        from core.models import AuditLog
        AuditLog.objects.create(
            user=submitted_by,
            action='submitted',
            model_name='CourseResult',
            object_id=result.id,
            object_repr=f"{result.student.username} - {result.course.code}",
            changes={'action': 'submitted', 'grade': result.grade, 'notes': notes}
        )
        
        return {
            'success': True,
            'message': f'Result submitted by HOD. Status: {result.status}',
            'result': result
        }
    
    @staticmethod
    def process_dean_approval(result, dean_approver, notes=''):
        """
        Process result approval by Dean.
        
        Args:
            result: CourseResult instance
            dean_approver: Dean user
            notes: Optional approval notes
        
        Returns:
            dict: Dean approval status
        """
        result.mark_dean_approved(dean_approver)
        
        from core.models import AuditLog
        AuditLog.objects.create(
            user=dean_approver,
            action='dean_approved',
            model_name='CourseResult',
            object_id=result.id,
            object_repr=f"{result.student.username} - {result.course.code}",
            changes={'action': 'dean_approved', 'grade': result.grade, 'notes': notes}
        )
        
        return {
            'success': True,
            'message': f'Result approved by Dean. Status: {result.status}',
            'result': result
        }
    
    @staticmethod
    def process_result_approval(result, approved_by, notes=''):
        """
        Process result approval by Exam Officer.
        
        Args:
            result: CourseResult instance
            approved_by: Exam Officer user
            notes: Optional approval notes
        
        Returns:
            dict: Approval status
        """
        result.mark_approved(approved_by)
        
        from core.models import AuditLog
        AuditLog.objects.create(
            user=approved_by,
            action='approved',
            model_name='CourseResult',
            object_id=result.id,
            object_repr=f"{result.student.username} - {result.course.code}",
            changes={'action': 'approved', 'grade': result.grade, 'notes': notes}
        )
        
        return {
            'success': True,
            'message': f'Result approved by Exam Officer. Status: {result.status}',
            'result': result
        }
    
    @staticmethod
    def publish_result(result, published_by):
        """
        Publish result making it visible to students.
        Automatically updates semester GPA and CGPA via signals.
        
        Args:
            result: CourseResult instance
            published_by: Admin/Exam Officer user
        
        Returns:
            dict: Publication status with GPA updates
        """
        result.publish(published_by)
        
        from core.models import AuditLog, Notification
        from core.gpa_calculator import GPACalculator
        
        # Log the publishing event
        AuditLog.objects.create(
            user=published_by,
            action='published',
            model_name='CourseResult',
            object_id=result.id,
            object_repr=f"{result.student.username} - {result.course.code}",
            changes={'action': 'published', 'grade': result.grade}
        )
        
        # Note: GPA updates happen automatically via signals
        
        return {
            'success': True,
            'message': f'Result published. Status: {result.status}',
            'result': result,
            'workflow_complete': True,
        }
    
    @staticmethod
    def get_semester_grading_status(semester, course=None):
        """
        Get grading status for all or specific course in a semester.
        
        Args:
            semester: Semester instance
            course: Optional Course instance to filter by
        
        Returns:
            dict: Status breakdown by status
        """
        from results.models import CourseResult
        
        query = CourseResult.objects.filter(semester=semester)
        if course:
            query = query.filter(course=course)
        
        statuses = {
            'total': query.count(),
            'draft': query.filter(status='draft').count(),
            'reviewed': query.filter(status='reviewed').count(),
            'approved': query.filter(status='approved').count(),
            'published': query.filter(status='published').count(),
        }
        
        statuses['pending'] = (statuses['draft'] + statuses['reviewed'] + 
                             statuses['approved'])
        
        return statuses
    
    @staticmethod
    def get_student_results_summary(student, semester=None):
        """
        Get summary of student's results.
        
        Args:
            student: User instance (student)
            semester: Optional Semester to filter by
        
        Returns:
            dict: Results summary with grades and GPA
        """
        from results.models import CourseResult, SemesterResult
        
        query = CourseResult.objects.filter(student=student, status='published')
        if semester:
            query = query.filter(semester=semester)
            try:
                sem_result = SemesterResult.objects.get(student=student, semester=semester)
                gpa = float(sem_result.gpa) if sem_result.gpa else None
            except SemesterResult.DoesNotExist:
                gpa = None
        else:
            # Get all semester results
            semester_results = SemesterResult.objects.filter(student=student)
            if semester_results.exists():
                total_gpa = sum(float(sr.gpa) for sr in semester_results if sr.gpa)
                gpa = total_gpa / semester_results.count() if semester_results.count() > 0 else None
            else:
                gpa = None
        
        courses = []
        for result in query:
            courses.append({
                'course': result.course.code,
                'title': result.course.title,
                'grade': result.grade,
                'grade_point': float(result.grade_point) if result.grade_point else None,
                'weighted_score': float(result.weighted_score) if result.weighted_score else None,
                'credits': result.course.credit_units,
            })
        
        return {
            'total_results': query.count(),
            'gpa': gpa,
            'courses': courses,
        }
    
    @staticmethod
    def get_result_workflow_status(result):
        """
        Get detailed workflow status for a single result.
        Shows current stage and who approved at each stage.
        
        Args:
            result: CourseResult instance
        
        Returns:
            dict: Complete workflow status
        """
        return {
            'current_status': result.status,
            'is_locked': result.status in ['dean_approved', 'approved', 'published'],
            'can_edit': result.status in ['draft', 'reviewed'],
            'workflow': {
                'entered': {
                    'completed': True,
                    'staged': 'Scores Entered',
                    'by': result.entered_by.username if result.entered_by else None,
                    'date': result.entered_date,
                },
                'reviewed': {
                    'completed': result.status in ['reviewed', 'dean_approved', 'approved', 'published'],
                    'staged': 'HOD Review',
                    'by': result.reviewed_by.username if result.reviewed_by else None,
                    'date': result.reviewed_date,
                },
                'dean_approved': {
                    'completed': result.status in ['dean_approved', 'approved', 'published'],
                    'staged': 'Dean Approval',
                    'by': result.dean_approved_by.username if result.dean_approved_by else None,
                    'date': result.dean_approved_date,
                },
                'approved': {
                    'completed': result.status in ['approved', 'published'],
                    'staged': 'Exam Officer Approval',
                    'by': result.approved_by.username if result.approved_by else None,
                    'date': result.approved_date,
                },
                'published': {
                    'completed': result.status == 'published',
                    'staged': 'Published to Student',
                    'by': result.published_by.username if result.published_by else None,
                    'date': result.published_date,
                },
            },
            'grade_locked': result.status in ['dean_approved', 'approved', 'published'],
            'message': f"Result is in {result.get_status_display()} stage. {'Grade is locked and cannot be edited.' if result.status in ['dean_approved', 'approved', 'published'] else 'Scores can still be edited.'}",
        }
    
    @staticmethod
    def get_semester_approval_status(semester):
        """
        Get approval status for all results in a semester.
        
        Args:
            semester: Semester instance
        
        Returns:
            dict: Status breakdown by stage
        """
        from results.models import CourseResult
        
        query = CourseResult.objects.filter(semester=semester)
        
        return {
            'semester': str(semester),
            'total_results': query.count(),
            'stage_breakdown': {
                'draft': {
                    'count': query.filter(status='draft').count(),
                    'label': 'Pending HOD Review',
                },
                'reviewed': {
                    'count': query.filter(status='reviewed').count(),
                    'label': 'Pending Dean Approval',
                },
                'dean_approved': {
                    'count': query.filter(status='dean_approved').count(),
                    'label': 'Pending Exam Officer Approval',
                },
                'approved': {
                    'count': query.filter(status='approved').count(),
                    'label': 'Approved, Pending Publication',
                },
                'published': {
                    'count': query.filter(status='published').count(),
                    'label': 'Published to Students',
                },
            },
            'completion_percentage': (query.filter(status='published').count() / query.count() * 100) if query.count() > 0 else 0,
        }
    
    @staticmethod
    def check_can_edit_result(result, user):
        """
        Check if a user can edit a result's scores.
        
        Args:
            result: CourseResult instance
            user: User instance
        
        Returns:
            dict: Permission check result
        """
        # Get user roles
        user_roles = user.roles.values_list('name', flat=True)
        
        # Cannot edit if locked
        if result.status in ['dean_approved', 'approved', 'published']:
            return {
                'can_edit': False,
                'reason': f"Cannot edit scores in {result.get_status_display()} status. Grade is locked after Dean approval.",
                'status': result.status,
            }
        
        # Lecturer can edit own entries in draft status
        if result.status == 'draft' and result.entered_by == user:
            return {
                'can_edit': True,
                'reason': 'You are the lecturer who entered this result and it is in draft status.',
                'status': result.status,
            }
        
        #System Admin can edit in draft/reviewed
        if 'System Admin' in user_roles and result.status in ['draft', 'reviewed']:
            return {
                'can_edit': True,
                'reason': 'System Admin can edit results in draft or reviewed status.',
                'status': result.status,
            }
        
        return {
            'can_edit': False,
            'reason': 'You do not have permission to edit this result.',
            'status': result.status,
        }
    
    @staticmethod
    def check_workflow_progression(result, requested_status, user):
        """
        Check if workflow can progress to the next stage.
        Ensures proper authorization and status transitions.
        
        Args:
            result: CourseResult instance
            requested_status: Target status to move to
            user: User requesting the change
        
        Returns:
            dict: Workflow progression check
        """
        from django.contrib.auth.models import Group
        
        current_status = result.status
        user_roles = user.roles.values_list('name', flat=True) if hasattr(user, 'roles') else []
        
        # Valid transitions
        valid_transitions = {
            'draft': ['reviewed'],
            'reviewed': ['dean_approved'],
            'dean_approved': ['approved'],
            'approved': ['published'],
        }
        
        # Check if transition is valid
        if requested_status not in valid_transitions.get(current_status, []):
            return {
                'can_progress': False,
                'reason': f"Cannot transition from {current_status} to {requested_status}. Must follow: draft → reviewed → dean_approved → approved → published",
                'valid_next_stages': valid_transitions.get(current_status, []),
            }
        
        # Check permissions based on requested status
        permission_map = {
            'reviewed': ['HOD', 'System Admin', 'University Admin'],
            'dean_approved': ['Dean', 'System Admin', 'University Admin'],
            'approved': ['Exam Officer', 'System Admin', 'University Admin'],
            'published': ['Exam Officer', 'System Admin', 'University Admin'],
        }
        
        required_roles = permission_map.get(requested_status, [])
        has_permission = any(role in user_roles for role in required_roles)
        
        if not has_permission:
            return {
                'can_progress': False,
                'reason': f"You don't have permission to mark as {requested_status}. Required roles: {', '.join(required_roles)}",
                'required_roles': required_roles,
                'user_roles': list(user_roles),
            }
        
        return {
            'can_progress': True,
            'reason': f"You can progress this result to {requested_status}",
            'next_status': requested_status,
            'user_role': list(user_roles),
        }
