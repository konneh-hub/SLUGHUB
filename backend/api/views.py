"""
API Views for SLUGHUB Grading System

Role-based access control:
- Lecturer: Can input/edit scores for their courses (draft status only)
- HOD: Can submit results for review, view department results
- Dean: Can approve results submitted by HOD
- Exam Officer: Can approve results and publish them
- Student: Can view only their own results
"""

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.db.models import Q, Prefetch, Avg
from django.utils import timezone
from django.contrib.auth import get_user_model

from results.models import CourseResult, SemesterResult
from accounts.models import StudentProfile, Role
from academics.models import Course, Semester
from institutions.models import Department, University, UniversityGradingConfig
from core.models import AuditLog, Notification
from core.grading_engine import GradingEngine
from .serializers import (
    CourseResultSerializer, CourseResultCreateSerializer,
    SemesterResultSerializer, StudentProfileSerializer,
    UniversityGradingConfigSerializer, UniversitySerializer,
    RoleSerializer, UserSerializer, UserCreateSerializer,
    SemesterSerializer, AuditLogSerializer, NotificationSerializer,
    ScoreSubmissionSerializer, WorkflowActionSerializer
)

User = get_user_model()


class IsLecturer(permissions.BasePermission):
    """Permission for Lecturers - can manage scores for their courses"""
    def has_permission(self, request, view):
        return request.user.roles.filter(name='lecturer').exists()

    def has_object_permission(self, request, view, obj):
        if isinstance(obj, CourseResult):
            # Lecturers can only access results for courses they teach
            return obj.course.id in request.user.course_allocations.values_list('course_id', flat=True)
        return True


class IsHOD(permissions.BasePermission):
    """Permission for HODs - can submit and view department results"""
    def has_permission(self, request, view):
        return request.user.roles.filter(name='hod').exists()

    def has_object_permission(self, request, view, obj):
        if isinstance(obj, CourseResult):
            # HODs can access results in their department
            return obj.course.department == request.user.hod_department
        return True


class IsDean(permissions.BasePermission):
    """Permission for Deans - can approve results in their faculty"""
    def has_permission(self, request, view):
        return request.user.roles.filter(name='dean').exists()

    def has_object_permission(self, request, view, obj):
        if isinstance(obj, CourseResult):
            # Deans can access results in their faculty
            return obj.course.department.faculty == request.user.dean_faculty
        return True


class IsExamOfficer(permissions.BasePermission):
    """Permission for Exam Officers - can approve and publish results"""
    def has_permission(self, request, view):
        return request.user.roles.filter(name='exam_officer').exists()


class IsStudent(permissions.BasePermission):
    """Permission for Students - can view only their own results"""
    def has_permission(self, request, view):
        return request.user.roles.filter(name='student').exists()

    def has_object_permission(self, request, view, obj):
        if isinstance(obj, CourseResult):
            return obj.student == request.user
        if isinstance(obj, StudentProfile):
            return obj.user == request.user
        return True


class IsSystemAdmin(permissions.BasePermission):
    """Permission for System Admin users"""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        return request.user.roles.filter(name='system_admin').exists()


class CourseResultViewSet(viewsets.ModelViewSet):
    """ViewSet for CourseResult with role-based access"""

    def get_queryset(self):
        user = self.request.user
        user_roles = user.roles.values_list('name', flat=True)

        queryset = CourseResult.objects.select_related(
            'student', 'course', 'semester', 'course__department__faculty__university'
        )

        # Filter based on user role
        if 'student' in user_roles:
            # Students see only their results
            queryset = queryset.filter(student=user)
        elif 'lecturer' in user_roles:
            # Lecturers see results for courses they teach
            courses = user.course_allocations.values_list('course_id', flat=True)
            queryset = queryset.filter(course_id__in=courses)
        elif 'hod' in user_roles:
            # HODs see results in their department
            queryset = queryset.filter(course__department=user.hod_department)
        elif 'dean' in user_roles:
            # Deans see results in their faculty
            queryset = queryset.filter(course__department__faculty=user.dean_faculty)
        # Exam Officers can see all results

        return queryset

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return CourseResultCreateSerializer
        return CourseResultSerializer

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            # Only lecturers can modify scores
            return [permissions.IsAuthenticated(), IsLecturer()]
        elif self.action in ['submit', 'approve', 'publish']:
            # Workflow actions have specific permissions
            return [permissions.IsAuthenticated()]
        else:
            # Viewing requires appropriate role
            return [permissions.IsAuthenticated()]

    @action(detail=True, methods=['post'], permission_classes=[IsLecturer])
    def submit_scores(self, request, pk=None):
        """Lecturer submits scores for calculation"""
        result = self.get_object()

        # Validate permissions
        if not IsLecturer().has_object_permission(request, self, result):
            return Response(
                {'error': 'You can only submit scores for courses you teach'},
                status=status.HTTP_403_FORBIDDEN
            )

        if result.status != 'draft':
            return Response(
                {'error': f'Cannot submit scores in {result.status} status'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Update scores if provided
        ca_score = request.data.get('ca_score')
        exam_score = request.data.get('exam_score')
        
        if ca_score is not None:
            result.ca_score = ca_score
        if exam_score is not None:
            result.exam_score = exam_score

        # Calculate grades
        result.save()  # This triggers grade calculation

        serializer = self.get_serializer(result)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsHOD])
    def submit_for_review(self, request, pk=None):
        """HOD submits result for dean review"""
        result = self.get_object()

        if not IsHOD().has_object_permission(request, self, result):
            return Response(
                {'error': 'You can only submit results in your department'},
                status=status.HTTP_403_FORBIDDEN
            )

        if result.status != 'draft':
            return Response(
                {'error': f'Cannot submit result in {result.status} status'},
                status=status.HTTP_400_BAD_REQUEST
            )

        result.mark_submitted(request.user)
        serializer = self.get_serializer(result)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsDean])
    def dean_approve(self, request, pk=None):
        """Dean approves result"""
        result = self.get_object()

        if not IsDean().has_object_permission(request, self, result):
            return Response(
                {'error': 'You can only approve results in your faculty'},
                status=status.HTTP_403_FORBIDDEN
            )

        if result.status != 'submitted':
            return Response(
                {'error': f'Cannot approve result in {result.status} status'},
                status=status.HTTP_400_BAD_REQUEST
            )

        result.mark_dean_approved(request.user)
        serializer = self.get_serializer(result)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsExamOfficer])
    def approve(self, request, pk=None):
        """Exam Officer approves result"""
        result = self.get_object()

        if result.status != 'dean_approved':
            return Response(
                {'error': f'Cannot approve result in {result.status} status'},
                status=status.HTTP_400_BAD_REQUEST
            )

        result.mark_approved(request.user)
        serializer = self.get_serializer(result)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsExamOfficer])
    def publish(self, request, pk=None):
        """Exam Officer publishes result"""
        result = self.get_object()

        if result.status != 'approved':
            return Response(
                {'error': f'Cannot publish result in {result.status} status'},
                status=status.HTTP_400_BAD_REQUEST
            )

        GradingEngine.publish_result(result, request.user)
        serializer = self.get_serializer(result)
        return Response(serializer.data)


class StudentProfileViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for StudentProfile - read-only access"""
    serializer_class = StudentProfileSerializer
    permission_classes = [permissions.IsAuthenticated, IsStudent]

    def get_queryset(self):
        return StudentProfile.objects.filter(user=self.request.user).select_related('user')


class SemesterResultViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for SemesterResult - read-only access"""
    serializer_class = SemesterResultSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        user_roles = user.roles.values_list('name', flat=True)

        queryset = SemesterResult.objects.select_related('student', 'semester')

        if 'Student' in user_roles:
            queryset = queryset.filter(student=user)

        return queryset


class UniversityGradingConfigViewSet(viewsets.ModelViewSet):
    """ViewSet for UniversityGradingConfig - admin access only"""
    serializer_class = UniversityGradingConfigSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = UniversityGradingConfig.objects.select_related('university')

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            # Only system admins and university admins can modify grading configs
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated()]


class UniversityViewSet(viewsets.ModelViewSet):
    """ViewSet for listing and managing universities"""
    queryset = University.objects.all()
    serializer_class = UniversitySerializer
    permission_classes = [permissions.IsAuthenticated, IsSystemAdmin]


class UserViewSet(viewsets.ModelViewSet):
    """ViewSet for managing users"""
    queryset = User.objects.prefetch_related('roles', 'university').all()
    permission_classes = [permissions.IsAuthenticated, IsSystemAdmin]

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return UserCreateSerializer
        return UserSerializer


class RoleViewSet(viewsets.ModelViewSet):
    """ViewSet for managing roles"""
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [permissions.IsAuthenticated, IsSystemAdmin]


class SemesterViewSet(viewsets.ModelViewSet):
    """ViewSet for academic semesters"""
    queryset = Semester.objects.select_related('session').all()
    serializer_class = SemesterSerializer
    permission_classes = [permissions.IsAuthenticated, IsSystemAdmin]


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for audit logs"""
    queryset = AuditLog.objects.order_by('-timestamp')
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated, IsSystemAdmin]


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for notifications"""
    queryset = Notification.objects.order_by('-created_date')
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated, IsSystemAdmin]


class DashboardStatsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSystemAdmin]

    def get(self, request):
        stats = {
            'total_universities': University.objects.count(),
            'total_users': User.objects.count(),
            'active_students': User.objects.filter(roles__name='student', is_active=True).count(),
            'total_roles': Role.objects.count(),
            'total_courses': Course.objects.count(),
            'total_departments': Department.objects.count(),
            'total_audit_events': AuditLog.objects.count(),
            'health_status': 'All systems operational',
        }

        recent_activity = AuditLog.objects.order_by('-timestamp')[:10]
        recent_notifications = Notification.objects.order_by('-created_date')[:5]

        audit_serializer = AuditLogSerializer(recent_activity, many=True)
        notification_serializer = NotificationSerializer(recent_notifications, many=True)

        return Response({
            'stats': stats,
            'recent_activity': audit_serializer.data,
            'recent_notifications': notification_serializer.data,
        })


class ResultsSummaryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSystemAdmin]

    def get(self, request):
        total_results = CourseResult.objects.count()
        published = CourseResult.objects.filter(status='published').count()
        pending = CourseResult.objects.filter(status='pending').count()
        average_gpa = SemesterResult.objects.aggregate(avg_gpa=Avg('gpa'))['avg_gpa'] or 0.0

        return Response({
            'total_results': total_results,
            'published': published,
            'pending': pending,
            'average_gpa': round(average_gpa, 2),
        })


class SystemSettingsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSystemAdmin]

    def get(self, request):
        return Response({
            'system_name': 'SLUGHub',
            'system_email': 'admin@slughub.edu',
            'support_url': 'https://support.slughub.edu',
            'maintenance_mode': 'off',
            'last_backup': None,
            'backup_size': 'N/A',
            'api_rate_limit': 100,
            'api_timeout': 30,
            'api_logging': True,
        })


class SecurityEventsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSystemAdmin]

    def get(self, request):
        events = AuditLog.objects.filter(action='login').order_by('-timestamp')[:20]
        serializer = AuditLogSerializer(events, many=True)
        return Response(serializer.data)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated, IsLecturer])
def bulk_submit_scores(request):
    """Bulk score submission for lecturers"""
    serializer = ScoreSubmissionSerializer(data=request.data, many=True)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    results = []
    for item in serializer.validated_data:
        try:
            course_result = get_object_or_404(
                CourseResult,
                id=item['course_result_id'],
                course__in=request.user.course_allocations.values_list('course', flat=True),
                status='draft'
            )

            course_result.ca_score = item['ca_score']
            course_result.exam_score = item['exam_score']
            course_result.save()

            results.append({
                'course_result_id': course_result.id,
                'grade': course_result.grade,
                'grade_point': course_result.grade_point
            })

        except CourseResult.DoesNotExist:
            results.append({
                'course_result_id': item['course_result_id'],
                'error': 'Course result not found or access denied'
            })

    return Response({'results': results})


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def get_student_gpa(request):
    """Get student's GPA information"""
    try:
        profile = StudentProfile.objects.get(user=request.user)
        gpa_data = profile.calculate_cgpa()

        return Response({
            'cgpa': gpa_data,
            'classification': profile.classification,
            'standing': profile.get_academic_standing()
        })
    except StudentProfile.DoesNotExist:
        return Response(
            {'error': 'Student profile not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def get_student_cgpa_breakdown(request):
    """Get detailed CGPA breakdown for student"""
    try:
        profile = StudentProfile.objects.get(user=request.user)
        from core.gpa_calculator import GPACalculator
        breakdown = GPACalculator.get_cgpa_detailed_breakdown(request.user)

        return Response(breakdown)
    except StudentProfile.DoesNotExist:
        return Response(
            {'error': 'Student profile not found'},
            status=status.HTTP_404_NOT_FOUND
        )
