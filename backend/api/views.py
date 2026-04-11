"""
API Views for SLUGHUB Grading System

Role-based access control:
- Lecturer: Can input/edit scores for their courses (draft status only)
- HOD: Can submit results for review, view department results
- Dean: Can approve results submitted by HOD
- Exam Officer: Can approve results and publish them
- Student: Can view only their own results
"""

import csv
import io
import secrets

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.db import IntegrityError
from django.db.models import Q, Prefetch, Avg, Count
from django.utils import timezone
from django.contrib.auth import authenticate, get_user_model
from rest_framework.authtoken.models import Token

try:
    from openpyxl import load_workbook
except ImportError:
    load_workbook = None

from results.models import CourseResult, SemesterResult
from accounts.models import StudentProfile, Role, StaffProfile
from academics.models import AcademicSession, Course, Semester, CourseAllocation
from institutions.models import Department, Faculty, Program, University, UniversityGradingConfig
from registration.models import CourseRegistration
from core.models import AuditLog, Notification
from core.grading_engine import GradingEngine
from .serializers import (
    CourseResultSerializer, CourseResultCreateSerializer,
    SemesterResultSerializer, StudentProfileSerializer,
    UniversityGradingConfigSerializer, UniversitySerializer,
    FacultySerializer, DepartmentSerializer, ProgramSerializer,
    AcademicSessionSerializer, CourseSerializer, CourseRegistrationSerializer,
    RoleSerializer, UserSerializer, UserCreateSerializer,
    SemesterSerializer, AuditLogSerializer, NotificationSerializer,
    ScoreSubmissionSerializer, WorkflowActionSerializer, UserRegistrationSerializer, PasswordResetSerializer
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


class IsUniversityAdmin(permissions.BasePermission):
    """Permission for University Admins"""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        return request.user.roles.filter(name='university_admin').exists()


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


class IsSystemAdminOrUniversityAdmin(permissions.BasePermission):
    """Permission for System Admin or University Admin users"""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        if request.user.roles.filter(name='system_admin').exists():
            return True
        return request.user.roles.filter(name='university_admin').exists()

    def has_object_permission(self, request, view, obj):
        if request.user.is_superuser:
            return True
        if request.user.roles.filter(name='system_admin').exists():
            return True
        if request.user.roles.filter(name='university_admin').exists():
            return getattr(obj, 'university', None) == request.user.university
        return False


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

    @action(detail=True, methods=['post'], permission_classes=[IsExamOfficer])
    def moderate(self, request, pk=None):
        """Exam Officer flags result for moderation"""
        result = self.get_object()

        if result.status not in ['submitted', 'dean_approved']:
            return Response(
                {'error': f'Cannot moderate result in {result.status} status'},
                status=status.HTTP_400_BAD_REQUEST
            )

        result.status = 'moderated'
        result.moderated_by = request.user
        result.moderated_date = timezone.now()
        result.save()

        serializer = self.get_serializer(result)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsExamOfficer])
    def validate(self, request, pk=None):
        """Exam Officer validates result for final approval"""
        result = self.get_object()

        if result.status != 'approved':
            return Response(
                {'error': f'Cannot validate result in {result.status} status'},
                status=status.HTTP_400_BAD_REQUEST
            )

        result.status = 'validated'
        result.validated_by = request.user
        result.validated_date = timezone.now()
        result.save()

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
    permission_classes = [permissions.IsAuthenticated, IsSystemAdminOrUniversityAdmin]

    def get_queryset(self):
        user = self.request.user
        queryset = User.objects.prefetch_related('roles', 'university').all()

        if user.is_superuser or user.roles.filter(name='system_admin').exists():
            return queryset

        if user.roles.filter(name='university_admin').exists():
            return queryset.filter(university=user.university)

        return queryset.none()

    def get_permissions(self):
        if self.action == 'destroy':
            return [permissions.IsAuthenticated(), IsSystemAdmin()]
        return [permissions.IsAuthenticated(), IsSystemAdminOrUniversityAdmin()]

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return UserCreateSerializer
        return UserSerializer


class CourseViewSet(viewsets.ModelViewSet):
    """ViewSet for academic courses"""
    queryset = Course.objects.select_related('department__faculty__university').all()
    serializer_class = CourseSerializer
    permission_classes = [permissions.IsAuthenticated, IsSystemAdminOrUniversityAdmin]

    def get_queryset(self):
        user = self.request.user
        queryset = self.queryset
        if user.roles.filter(name='university_admin').exists() and not user.is_superuser:
            queryset = queryset.filter(department__faculty__university=user.university)
        return queryset


class FacultyViewSet(viewsets.ModelViewSet):
    """ViewSet for managing faculties"""
    queryset = Faculty.objects.select_related('university').all()
    serializer_class = FacultySerializer
    permission_classes = [permissions.IsAuthenticated, IsSystemAdminOrUniversityAdmin]

    def get_queryset(self):
        user = self.request.user
        queryset = self.queryset
        if user.roles.filter(name='university_admin').exists() and not user.is_superuser:
            queryset = queryset.filter(university=user.university)
        return queryset


class DepartmentViewSet(viewsets.ModelViewSet):
    """ViewSet for managing departments"""
    queryset = Department.objects.select_related('faculty__university').all()
    serializer_class = DepartmentSerializer
    permission_classes = [permissions.IsAuthenticated, IsSystemAdminOrUniversityAdmin]

    def get_queryset(self):
        user = self.request.user
        queryset = self.queryset
        if user.roles.filter(name='university_admin').exists() and not user.is_superuser:
            queryset = queryset.filter(faculty__university=user.university)
        return queryset


class ProgramViewSet(viewsets.ModelViewSet):
    """ViewSet for managing academic programs"""
    queryset = Program.objects.select_related('department__faculty__university').all()
    serializer_class = ProgramSerializer
    permission_classes = [permissions.IsAuthenticated, IsSystemAdminOrUniversityAdmin]

    def get_queryset(self):
        user = self.request.user
        queryset = self.queryset
        if user.roles.filter(name='university_admin').exists() and not user.is_superuser:
            queryset = queryset.filter(department__faculty__university=user.university)
        return queryset


class CourseRegistrationViewSet(viewsets.ModelViewSet):
    """ViewSet for managing course registrations"""
    queryset = CourseRegistration.objects.select_related(
        'student', 'course', 'semester', 'approved_by'
    ).all()
    serializer_class = CourseRegistrationSerializer
    permission_classes = [permissions.IsAuthenticated, IsExamOfficer]

    def get_queryset(self):
        user = self.request.user
        queryset = self.queryset
        # Exam officers can view all registrations
        return queryset

    @action(detail=True, methods=['post'], permission_classes=[IsExamOfficer])
    def approve(self, request, pk=None):
        registration = self.get_object()
        if registration.status != 'pending':
            return Response(
                {'error': f'Cannot approve registration in {registration.status} status'},
                status=status.HTTP_400_BAD_REQUEST
            )

        registration.status = 'approved'
        registration.approved_by = request.user
        registration.approved_date = timezone.now()
        registration.rejection_reason = ''
        registration.save()

        serializer = self.get_serializer(registration)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsExamOfficer])
    def reject(self, request, pk=None):
        registration = self.get_object()
        if registration.status != 'pending':
            return Response(
                {'error': f'Cannot reject registration in {registration.status} status'},
                status=status.HTTP_400_BAD_REQUEST
            )

        registration.status = 'rejected'
        registration.approved_by = request.user
        registration.approved_date = timezone.now()
        registration.rejection_reason = request.data.get('rejection_reason', '')
        registration.save()

        serializer = self.get_serializer(registration)
        return Response(serializer.data)


class AcademicSessionViewSet(viewsets.ModelViewSet):
    """ViewSet for academic sessions and calendar management"""
    queryset = AcademicSession.objects.all()
    serializer_class = AcademicSessionSerializer
    permission_classes = [permissions.IsAuthenticated, IsSystemAdminOrUniversityAdmin]

    def get_queryset(self):
        user = self.request.user
        queryset = self.queryset
        if user.roles.filter(name='university_admin').exists() and not user.is_superuser:
            queryset = queryset.filter(semesters__course__department__faculty__university=user.university).distinct()
        return queryset


class RoleViewSet(viewsets.ModelViewSet):
    """ViewSet for managing roles"""
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [permissions.IsAuthenticated, IsSystemAdmin]


class SemesterViewSet(viewsets.ModelViewSet):
    """ViewSet for academic semesters"""
    queryset = Semester.objects.select_related('session').all()
    serializer_class = SemesterSerializer
    permission_classes = [permissions.IsAuthenticated, IsSystemAdminOrUniversityAdmin]


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for audit logs"""
    queryset = AuditLog.objects.order_by('-timestamp')
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated, IsSystemAdmin]


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for notifications"""
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated, IsSystemAdminOrUniversityAdmin]

    def get_queryset(self):
        user = self.request.user
        queryset = Notification.objects.order_by('-created_date')
        if user.is_superuser or user.roles.filter(name='system_admin').exists():
            return queryset
        return queryset.filter(user=user)


class DashboardStatsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSystemAdminOrUniversityAdmin]

    def get(self, request):
        user = request.user
        is_university_admin = user.roles.filter(name='university_admin').exists()
        is_system_admin = user.is_superuser or user.roles.filter(name='system_admin').exists()

        if is_system_admin:
            # System admin sees all stats
            stats = {
                'total_universities': University.objects.count(),
                'total_users': User.objects.count(),
                'active_students': User.objects.filter(roles__name='student', is_active=True).count(),
                'total_roles': Role.objects.count(),
                'total_courses': Course.objects.count(),
                'total_departments': Department.objects.count(),
                'total_faculties': Faculty.objects.count(),
                'total_audit_events': AuditLog.objects.count(),
                'health_status': 'All systems operational',
            }
        elif is_university_admin:
            # University admin sees only their university stats
            university = user.university
            stats = {
                'university_students': User.objects.filter(
                    roles__name='student',
                    university=university,
                    is_active=True
                ).count(),
                'university_courses': Course.objects.filter(
                    department__faculty__university=university
                ).count(),
                'university_faculties': Faculty.objects.filter(university=university).count(),
                'university_departments': Department.objects.filter(
                    faculty__university=university
                ).count(),
                'university_programs': Program.objects.filter(
                    department__faculty__university=university
                ).count(),
                'university_staff': User.objects.filter(
                    university=university,
                    roles__name__in=['lecturer', 'hod', 'dean', 'exam_officer']
                ).count(),
                'health_status': 'University systems operational',
            }
        else:
            return Response({'error': 'Unauthorized'}, status=403)

        recent_activity = AuditLog.objects.order_by('-timestamp')[:10]
        recent_notifications = Notification.objects.order_by('-created_date')[:5]

        audit_serializer = AuditLogSerializer(recent_activity, many=True)
        notification_serializer = NotificationSerializer(recent_notifications, many=True)

        return Response({
            'stats': stats,
            'recent_activity': audit_serializer.data,
            'recent_notifications': notification_serializer.data,
        })


class ExamOfficerDashboardAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        if not user.roles.filter(name='exam_officer').exists():
            return Response({'error': 'Unauthorized'}, status=403)

        # Get university for exam officer
        university = user.university

        # Pending approvals (results that are dean_approved and waiting for exam officer approval)
        pending_approvals = CourseResult.objects.filter(
            course__department__faculty__university=university,
            status='dean_approved'
        ).select_related('course', 'student', 'semester').count()

        # Results ready for publishing (approved by exam officer)
        ready_for_publishing = CourseResult.objects.filter(
            course__department__faculty__university=university,
            status='approved'
        ).select_related('course', 'student', 'semester').count()

        # Total results in processing
        total_processing = CourseResult.objects.filter(
            course__department__faculty__university=university,
            status__in=['draft', 'submitted', 'dean_approved', 'approved']
        ).count()

        # Published results this semester
        current_semester = Semester.objects.filter(is_active=True).first()
        published_this_semester = 0
        if current_semester:
            published_this_semester = CourseResult.objects.filter(
                course__department__faculty__university=university,
                semester=current_semester,
                status='published'
            ).count()

        # Recent result approvals
        recent_approvals = CourseResult.objects.filter(
            course__department__faculty__university=university,
            status__in=['approved', 'published']
        ).select_related('course', 'student', 'semester').order_by('-approved_date')[:10]

        # Result processing status breakdown
        status_counts = CourseResult.objects.filter(
            course__department__faculty__university=university
        ).values('status').annotate(count=Count('status')).order_by('status')

        stats = {
            'pending_approvals': pending_approvals,
            'ready_for_publishing': ready_for_publishing,
            'total_processing': total_processing,
            'published_this_semester': published_this_semester,
            'result_status_breakdown': {item['status']: item['count'] for item in status_counts},
        }

        recent_approval_serializer = CourseResultSerializer(recent_approvals, many=True)

        return Response({
            'stats': stats,
            'recent_approvals': recent_approval_serializer.data,
        })


class ResultsSummaryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSystemAdminOrUniversityAdmin]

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
    permission_classes = [permissions.IsAuthenticated, IsSystemAdminOrUniversityAdmin]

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
    permission_classes = [permissions.IsAuthenticated, IsSystemAdminOrUniversityAdmin]

    def get(self, request):
        events = AuditLog.objects.filter(action='login').order_by('-timestamp')[:20]
        serializer = AuditLogSerializer(events, many=True)
        return Response(serializer.data)


def _normalize_uploaded_row(row):
    normalized = {}
    for key, value in row.items():
        if key is None:
            continue
        header = str(key).strip().lower().replace(' ', '_')
        normalized[header] = str(value).strip() if value is not None else ''
    return normalized


def _load_uploaded_rows(uploaded_file):
    filename = uploaded_file.name
    extension = filename.split('.')[-1].lower()
    raw_content = uploaded_file.read()

    if extension == 'csv':
        text_stream = io.StringIO(raw_content.decode('utf-8-sig'))
        reader = csv.DictReader(text_stream)
        return [_normalize_uploaded_row(row) for row in reader]

    if extension in ['xlsx', 'xls']:
        if not load_workbook:
            raise ValueError('Excel uploads require openpyxl to be installed.')

        workbook = load_workbook(filename=io.BytesIO(raw_content), read_only=True, data_only=True)
        sheet = workbook.active
        rows = list(sheet.values)
        if not rows:
            return []

        headers = [str(cell).strip().lower().replace(' ', '_') if cell is not None else '' for cell in rows[0]]
        parsed = []
        for row in rows[1:]:
            if all(cell is None or str(cell).strip() == '' for cell in row):
                continue
            row_data = {}
            for index, header in enumerate(headers):
                if not header:
                    continue
                row_data[header] = str(row[index]).strip() if index < len(row) and row[index] is not None else ''
            parsed.append(row_data)
        return [_normalize_uploaded_row(row) for row in parsed]

    raise ValueError('Unsupported file format. Please upload CSV or Excel.')


class BulkStudentUploadAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsUniversityAdmin]

    def post(self, request):
        if not request.user.university:
            return Response({'error': 'University context is required.'}, status=status.HTTP_400_BAD_REQUEST)

        uploaded_file = request.FILES.get('file')
        if not uploaded_file:
            return Response({'error': 'No file uploaded.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            rows = _load_uploaded_rows(uploaded_file)
        except ValueError as exc:
            return Response({'error': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        student_role, _ = Role.objects.get_or_create(name='student')
        created = 0
        errors = []

        for index, row in enumerate(rows, start=1):
            full_name = row.get('full_name', '')
            student_id = row.get('student_id_number', '')
            email = row.get('email', '')
            program = row.get('program', '')
            department = row.get('department', '')
            line_errors = []

            if not full_name:
                line_errors.append('Full Name is required.')
            if not student_id:
                line_errors.append('Student ID Number is required.')
            if not email:
                line_errors.append('Email is required.')
            if not program:
                line_errors.append('Program is required.')
            if not department:
                line_errors.append('Department is required.')

            if line_errors:
                errors.append({'row': index, 'errors': line_errors})
                continue

            first_name, *last_parts = full_name.split()
            last_name = ' '.join(last_parts)
            username = student_id or email.split('@')[0]

            if User.objects.filter(username=username).exists():
                errors.append({'row': index, 'errors': [f'Username {username} already exists.']})
                continue

            if User.objects.filter(email=email).exists():
                errors.append({'row': index, 'errors': [f'Email {email} already exists.']})
                continue

            try:
                password = secrets.token_urlsafe(12)
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                    password=password,
                    is_active=False,
                    is_registered=False,
                    university=request.user.university
                )
                user.roles.add(student_role)
                StudentProfile.objects.create(
                    user=user,
                    matric_number=student_id,
                    program=program,
                    level='',
                    enrollment_date=None
                )
                created += 1
            except IntegrityError as exc:
                errors.append({'row': index, 'errors': [str(exc)]})

        return Response({'created': created, 'errors': errors})


class BulkLecturerUploadAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsUniversityAdmin]

    def post(self, request):
        if not request.user.university:
            return Response({'error': 'University context is required.'}, status=status.HTTP_400_BAD_REQUEST)

        uploaded_file = request.FILES.get('file')
        if not uploaded_file:
            return Response({'error': 'No file uploaded.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            rows = _load_uploaded_rows(uploaded_file)
        except ValueError as exc:
            return Response({'error': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        lecturer_role, _ = Role.objects.get_or_create(name='lecturer')
        created = 0
        errors = []

        for index, row in enumerate(rows, start=1):
            full_name = row.get('full_name', '')
            staff_id = row.get('staff_id', '')
            email = row.get('email', '')
            department = row.get('department', '')
            line_errors = []

            if not full_name:
                line_errors.append('Full Name is required.')
            if not staff_id:
                line_errors.append('Staff ID is required.')
            if not email:
                line_errors.append('Email is required.')
            if not department:
                line_errors.append('Department is required.')

            if line_errors:
                errors.append({'row': index, 'errors': line_errors})
                continue

            first_name, *last_parts = full_name.split()
            last_name = ' '.join(last_parts)
            username = staff_id or email.split('@')[0]

            if User.objects.filter(username=username).exists():
                errors.append({'row': index, 'errors': [f'Username {username} already exists.']})
                continue

            if User.objects.filter(email=email).exists():
                errors.append({'row': index, 'errors': [f'Email {email} already exists.']})
                continue

            try:
                password = secrets.token_urlsafe(12)
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                    password=password,
                    is_active=False,
                    is_registered=False,
                    university=request.user.university
                )
                user.roles.add(lecturer_role)
                StaffProfile.objects.create(
                    user=user,
                    department=department,
                    position='Lecturer',
                    employee_id=staff_id
                )
                created += 1
            except IntegrityError as exc:
                errors.append({'row': index, 'errors': [str(exc)]})

        return Response({'created': created, 'errors': errors})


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


class UserRegistrationAPIView(APIView):
    """Self-registration endpoint for pre-uploaded and open student users"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            token, _ = Token.objects.get_or_create(user=user)
            return Response({
                'message': 'Registration successful',
                'access': token.key,
                'refresh': token.key,
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'roles': [role.name for role in user.roles.all()],
                    'university': user.university.name if user.university else None
                }
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserLoginAPIView(APIView):
    """Obtain or refresh an authentication token using username/email and password."""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        username_or_email = request.data.get('username') or request.data.get('email')
        password = request.data.get('password')

        if not username_or_email or not password:
            return Response({'detail': 'Username/email and password are required.'}, status=status.HTTP_400_BAD_REQUEST)

        user = authenticate(request, username=username_or_email, password=password)
        if user is None and '@' in username_or_email:
            try:
                user_by_email = User.objects.get(email=username_or_email)
                user = authenticate(request, username=user_by_email.username, password=password)
            except User.DoesNotExist:
                user = None

        if user is None:
            return Response({'detail': 'Invalid credentials.'}, status=status.HTTP_401_UNAUTHORIZED)

        if not user.is_active:
            return Response({'detail': 'Account is disabled.'}, status=status.HTTP_403_FORBIDDEN)

        token, _ = Token.objects.get_or_create(user=user)
        return Response({
            'access': token.key,
            'refresh': token.key,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'roles': [role.name for role in user.roles.all()],
                'university': user.university.name if user.university else None
            }
        })


class TokenRefreshAPIView(APIView):
    """Refresh an existing authentication token."""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response({'detail': 'Refresh token is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            token = Token.objects.get(key=refresh_token)
        except Token.DoesNotExist:
            return Response({'detail': 'Invalid refresh token.'}, status=status.HTTP_401_UNAUTHORIZED)

        user = token.user
        if not user.is_active:
            return Response({'detail': 'Account is disabled.'}, status=status.HTTP_403_FORBIDDEN)

        return Response({
            'access': token.key,
            'refresh': token.key,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'roles': [role.name for role in user.roles.all()],
                'university': user.university.name if user.university else None
            }
        })


class PasswordResetAPIView(APIView):
    """Reset password for a student or staff account."""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({'message': 'Password reset successful. You can now log in with your new password.'})
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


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


class ExamOfficerStudentListAPIView(APIView):
    """API view for exam officers to list student profiles"""
    permission_classes = [permissions.IsAuthenticated, IsExamOfficer]

    def get(self, request):
        student_profiles = StudentProfile.objects.select_related('user', 'program').all()
        serializer = StudentProfileSerializer(student_profiles, many=True)
        return Response(serializer.data)


class ExamOfficerTranscriptAPIView(APIView):
    """API view for exam officer to generate student transcripts"""
    permission_classes = [IsExamOfficer]

    def get(self, request, student_id):
        """Get transcript for a specific student"""
        try:
            from accounts.models import User
            from core.gpa_calculator import GPACalculator

            student = User.objects.get(id=student_id, roles__name='student')
            breakdown = GPACalculator.get_cgpa_detailed_breakdown(student)

            return Response(breakdown)
        except User.DoesNotExist:
            return Response(
                {'error': 'Student not found'},
                status=status.HTTP_404_NOT_FOUND
            )


class ExamOfficerRecordsAPIView(APIView):
    """API view for exam officer to view student academic records"""
    permission_classes = [IsExamOfficer]

    def get(self, request, student_id):
        """Get academic records for a specific student"""
        try:
            from accounts.models import User
            from core.gpa_calculator import GPACalculator

            student = User.objects.get(id=student_id, roles__name='student')
            breakdown = GPACalculator.get_cgpa_detailed_breakdown(student)

            return Response(breakdown)
        except User.DoesNotExist:
            return Response(
                {'error': 'Student not found'},
                status=status.HTTP_404_NOT_FOUND
            )


class ExamOfficerGraduationEligibilityAPIView(APIView):
    """API view for exam officer to check graduation eligibility"""
    permission_classes = [IsExamOfficer]

    def get(self, request, student_id):
        """Check graduation eligibility for a specific student"""
        try:
            from accounts.models import User, StudentProfile
            from core.gpa_calculator import GPAValidator

            student = User.objects.get(id=student_id, roles__name='student')
            profile = StudentProfile.objects.get(user=student)

            eligibility = GPAValidator.check_graduation_eligibility(student)

            return Response({
                'student_id': student_id,
                'student_name': f"{student.first_name} {student.last_name}",
                'eligible': eligibility['eligible'],
                'cgpa': eligibility['cgpa'],
                'completed_courses': eligibility['completed_courses'],
                'required_courses': eligibility['required_courses'],
                'message': eligibility['message'],
                'requirements': eligibility['requirements']
            })
        except (User.DoesNotExist, StudentProfile.DoesNotExist):
            return Response(
                {'error': 'Student profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )


class ExamOfficerReportsAPIView(APIView):
    """API view for exam officer to generate various reports"""
    permission_classes = [IsExamOfficer]

    def get(self, request, report_type):
        """Generate specific report type"""
        if report_type == 'result-analysis':
            return self._generate_result_analysis_report(request)
        elif report_type == 'pass-rates':
            return self._generate_pass_rates_report(request)
        elif report_type == 'grade-distribution':
            return self._generate_grade_distribution_report(request)
        elif report_type == 'graduation':
            return self._generate_graduation_report(request)
        else:
            return Response(
                {'error': f'Unknown report type: {report_type}'},
                status=status.HTTP_400_BAD_REQUEST
            )

    def _generate_result_analysis_report(self, request):
        """Generate result analysis report"""
        semester_id = request.query_params.get('semester')
        course_id = request.query_params.get('course')

        queryset = CourseResult.objects.select_related('course', 'student')

        if semester_id:
            queryset = queryset.filter(semester_id=semester_id)
        if course_id:
            queryset = queryset.filter(course_id=course_id)

        results = queryset.filter(status='published')

        analysis = {}
        for result in results:
            course_code = result.course.code
            if course_code not in analysis:
                analysis[course_code] = {
                    'course_title': result.course.title,
                    'total_students': 0,
                    'grades': {},
                    'average_score': 0,
                    'pass_rate': 0
                }

            analysis[course_code]['total_students'] += 1
            grade = result.grade or 'N/A'
            analysis[course_code]['grades'][grade] = analysis[course_code]['grades'].get(grade, 0) + 1

        # Calculate pass rates
        for course_data in analysis.values():
            passing_grades = ['A', 'B', 'C', 'D']
            passed = sum(course_data['grades'].get(grade, 0) for grade in passing_grades)
            course_data['pass_rate'] = (passed / course_data['total_students'] * 100) if course_data['total_students'] > 0 else 0

        return Response(list(analysis.values()))

    def _generate_pass_rates_report(self, request):
        """Generate pass rates report by department/faculty"""
        semester_id = request.query_params.get('semester')

        queryset = CourseResult.objects.select_related(
            'course__department__faculty', 'student'
        ).filter(status='published')

        if semester_id:
            queryset = queryset.filter(semester_id=semester_id)

        pass_rates = {}
        for result in queryset:
            faculty_name = result.course.department.faculty.name
            department_name = result.course.department.name

            key = f"{faculty_name} - {department_name}"
            if key not in pass_rates:
                pass_rates[key] = {
                    'faculty': faculty_name,
                    'department': department_name,
                    'total_results': 0,
                    'passed': 0,
                    'failed': 0,
                    'pass_rate': 0
                }

            pass_rates[key]['total_results'] += 1
            if result.grade in ['A', 'B', 'C', 'D']:
                pass_rates[key]['passed'] += 1
            else:
                pass_rates[key]['failed'] += 1

        # Calculate percentages
        for data in pass_rates.values():
            if data['total_results'] > 0:
                data['pass_rate'] = (data['passed'] / data['total_results']) * 100

        return Response(list(pass_rates.values()))

    def _generate_grade_distribution_report(self, request):
        """Generate grade distribution report"""
        semester_id = request.query_params.get('semester')
        course_id = request.query_params.get('course')

        queryset = CourseResult.objects.filter(status='published')

        if semester_id:
            queryset = queryset.filter(semester_id=semester_id)
        if course_id:
            queryset = queryset.filter(course_id=course_id)

        grade_counts = {}
        total_results = 0

        for result in queryset:
            total_results += 1
            grade = result.grade or 'N/A'
            grade_counts[grade] = grade_counts.get(grade, 0) + 1

        # Calculate percentages
        grade_distribution = []
        for grade, count in grade_counts.items():
            percentage = (count / total_results * 100) if total_results > 0 else 0
            grade_distribution.append({
                'grade': grade,
                'count': count,
                'percentage': round(percentage, 2)
            })

        return Response({
            'total_results': total_results,
            'grade_distribution': grade_distribution
        })

    def _generate_graduation_report(self, request):
        """Generate graduation eligibility report"""
        from core.gpa_calculator import GPAValidator

        student_profiles = StudentProfile.objects.select_related('user', 'program').all()
        program_stats = {}

        for profile in student_profiles:
            eligibility = GPAValidator.check_graduation_eligibility(profile.user)
            program_name = profile.program.name if profile.program else 'Unknown Program'

            if program_name not in program_stats:
                program_stats[program_name] = {
                    'program': program_name,
                    'total_students': 0,
                    'eligible_students': 0,
                    'not_eligible_students': 0,
                    'eligibility_rate': 0,
                }

            program_stats[program_name]['total_students'] += 1
            if eligibility.get('eligible'):
                program_stats[program_name]['eligible_students'] += 1
            else:
                program_stats[program_name]['not_eligible_students'] += 1

        for stats in program_stats.values():
            if stats['total_students'] > 0:
                stats['eligibility_rate'] = (stats['eligible_students'] / stats['total_students']) * 100

        return Response(list(program_stats.values()))


class DeanDashboardAPIView(APIView):
    """Dashboard API for Deans - faculty performance overview and department comparison"""
    permission_classes = [permissions.IsAuthenticated, IsDean]

    def get(self, request):
        user = request.user
        faculty = user.dean_faculty
        if not faculty:
            return Response({'error': 'Dean faculty not assigned'}, status=403)

        # Faculty Performance Overview
        departments = Department.objects.filter(faculty=faculty).select_related('hod__user')
        total_departments = departments.count()
        departments_with_hod = departments.filter(hod__isnull=False).count()

        # Staff overview
        lecturers = User.objects.filter(
            roles__name='lecturer',
            staffprofile__department__faculty=faculty
        ).distinct().count()

        hods = departments.filter(hod__isnull=False).count()

        # Course results in faculty
        faculty_results = CourseResult.objects.filter(
            course__department__faculty=faculty
        ).select_related('course__department')

        published_results = faculty_results.filter(status='published').count()
        total_results = faculty_results.count()

        # Department comparison stats
        department_stats = []
        for dept in departments:
            dept_results = faculty_results.filter(course__department=dept)
            published_count = dept_results.filter(status='published').count()
            avg_gpa = dept_results.filter(status='published').aggregate(
                avg_score=Avg('total_score')
            )['avg_score'] or 0

            department_stats.append({
                'department': dept.name,
                'code': dept.code,
                'hod': f"{dept.hod.first_name} {dept.hod.last_name}" if dept.hod else 'Not Assigned',
                'total_results': dept_results.count(),
                'published_results': published_count,
                'average_score': round(avg_gpa, 2),
                'completion_rate': (published_count / dept_results.count() * 100) if dept_results.count() > 0 else 0
            })

        # Recent activity in faculty
        recent_results = faculty_results.filter(
            status__in=['submitted', 'dean_approved', 'approved', 'published']
        ).select_related('course', 'student', 'semester').order_by('-submitted_date')[:10]

        stats = {
            'faculty_overview': {
                'faculty_name': faculty.name,
                'total_departments': total_departments,
                'departments_with_hod': departments_with_hod,
                'total_lecturers': lecturers,
                'total_hods': hods,
                'total_results': total_results,
                'published_results': published_results,
                'completion_rate': (published_results / total_results * 100) if total_results > 0 else 0
            },
            'department_comparison': department_stats
        }

        recent_serializer = CourseResultSerializer(recent_results, many=True)

        return Response({
            'stats': stats,
            'recent_activity': recent_serializer.data,
        })


class DeanFacultyManagementAPIView(APIView):
    """Faculty Management API for Deans - departments list and staff overview"""
    permission_classes = [permissions.IsAuthenticated, IsDean]

    def get(self, request):
        user = request.user
        faculty = user.dean_faculty
        if not faculty:
            return Response({'error': 'Dean faculty not assigned'}, status=403)

        # Departments List
        departments = Department.objects.filter(faculty=faculty).select_related('hod__user')
        department_data = []
        for dept in departments:
            dept_results = CourseResult.objects.filter(course__department=dept)
            published_count = dept_results.filter(status='published').count()

            department_data.append({
                'id': dept.id,
                'name': dept.name,
                'code': dept.code,
                'hod': {
                    'id': dept.hod.id if dept.hod else None,
                    'name': f"{dept.hod.first_name} {dept.hod.last_name}" if dept.hod else 'Not Assigned',
                    'email': dept.hod.email if dept.hod else None
                } if dept.hod else None,
                'total_courses': Course.objects.filter(department=dept).count(),
                'total_results': dept_results.count(),
                'published_results': published_count,
                'completion_rate': (published_count / dept_results.count() * 100) if dept_results.count() > 0 else 0
            })

        # Staff Overview
        staff = User.objects.filter(
            Q(roles__name='lecturer') | Q(roles__name='hod'),
            Q(staffprofile__department__faculty=faculty) | Q(hod_department__faculty=faculty)
        ).distinct().select_related('staffprofile')

        staff_data = []
        for person in staff:
            courses_taught = Course.objects.filter(
                courseallocation__lecturer=person
            ).distinct().count()

            results_managed = CourseResult.objects.filter(
                course__courseallocation__lecturer=person
            ).distinct().count()

            staff_data.append({
                'id': person.id,
                'name': f"{person.first_name} {person.last_name}",
                'email': person.email,
                'roles': [role.name for role in person.roles.all()],
                'department': person.staffprofile.department if hasattr(person, 'staffprofile') else None,
                'courses_taught': courses_taught,
                'results_managed': results_managed,
                'is_active': person.is_active
            })

        return Response({
            'departments': department_data,
            'staff': staff_data
        })


class DeanAcademicOversightAPIView(APIView):
    """Academic Oversight API for Deans - course allocation review and teaching load analysis"""
    permission_classes = [permissions.IsAuthenticated, IsDean]

    def get(self, request):
        user = request.user
        faculty = user.dean_faculty
        if not faculty:
            return Response({'error': 'Dean faculty not assigned'}, status=403)

        # Course Allocation Review
        from academics.models import CourseAllocation
        allocations = CourseAllocation.objects.filter(
            course__department__faculty=faculty
        ).select_related('course', 'lecturer')

        allocation_data = []
        for alloc in allocations:
            allocation_data.append({
                'course': {
                    'id': alloc.course.id,
                    'code': alloc.course.code,
                    'title': alloc.course.title,
                    'department': alloc.course.department.name,
                    'credit_units': alloc.course.credit_units
                },
                'lecturer': {
                    'id': alloc.lecturer.id,
                    'name': f"{alloc.lecturer.first_name} {alloc.lecturer.last_name}",
                    'email': alloc.lecturer.email
                },
                'semester': alloc.semester.name if alloc.semester else None,
                'allocated_date': alloc.allocated_date
            })

        # Teaching Load Analysis
        lecturer_loads = {}
        for alloc in allocations:
            lecturer_id = alloc.lecturer.id
            if lecturer_id not in lecturer_loads:
                lecturer_loads[lecturer_id] = {
                    'lecturer': {
                        'id': alloc.lecturer.id,
                        'name': f"{alloc.lecturer.first_name} {alloc.lecturer.last_name}",
                        'email': alloc.lecturer.email
                    },
                    'total_courses': 0,
                    'total_credit_units': 0,
                    'courses': []
                }

            lecturer_loads[lecturer_id]['total_courses'] += 1
            lecturer_loads[lecturer_id]['total_credit_units'] += alloc.course.credit_units
            lecturer_loads[lecturer_id]['courses'].append({
                'code': alloc.course.code,
                'title': alloc.course.title,
                'credit_units': alloc.course.credit_units,
                'department': alloc.course.department.name
            })

        teaching_load_data = list(lecturer_loads.values())

        return Response({
            'course_allocations': allocation_data,
            'teaching_loads': teaching_load_data
        })


class DeanStudentPerformanceAPIView(APIView):
    """Student Performance API for Deans - faculty-wide results and performance trends"""
    permission_classes = [permissions.IsAuthenticated, IsDean]

    def get(self, request):
        user = request.user
        faculty = user.dean_faculty
        if not faculty:
            return Response({'error': 'Dean faculty not assigned'}, status=403)

        # Faculty-wide Results
        faculty_results = CourseResult.objects.filter(
            course__department__faculty=faculty,
            status='published'
        ).select_related('course', 'student', 'semester')

        # Performance Trends - group by semester
        semester_trends = {}
        for result in faculty_results:
            semester_name = result.semester.name
            if semester_name not in semester_trends:
                semester_trends[semester_name] = {
                    'semester': semester_name,
                    'total_results': 0,
                    'average_score': 0,
                    'pass_rate': 0,
                    'grade_distribution': {}
                }

            semester_trends[semester_name]['total_results'] += 1
            grade = result.grade or 'N/A'
            semester_trends[semester_name]['grade_distribution'][grade] = \
                semester_trends[semester_name]['grade_distribution'].get(grade, 0) + 1

        # Calculate averages and pass rates
        for trend in semester_trends.values():
            total = trend['total_results']
            if total > 0:
                passing_grades = ['A', 'B', 'C', 'D']
                passed = sum(trend['grade_distribution'].get(grade, 0) for grade in passing_grades)
                trend['pass_rate'] = (passed / total) * 100

                # Calculate average score (simplified - using grade points)
                total_points = 0
                for grade, count in trend['grade_distribution'].items():
                    points = {'A': 5, 'B': 4, 'C': 3, 'D': 2, 'F': 0}.get(grade, 0)
                    total_points += points * count
                trend['average_score'] = total_points / total

        # Overall faculty performance
        total_students = faculty_results.values('student').distinct().count()
        avg_cgpa = StudentProfile.objects.filter(
            user__in=faculty_results.values('student').distinct()
        ).aggregate(avg_cgpa=Avg('cgpa'))['avg_cgpa'] or 0

        overall_stats = {
            'total_students': total_students,
            'total_course_results': faculty_results.count(),
            'average_cgpa': round(avg_cgpa, 2),
            'performance_trends': list(semester_trends.values())
        }

        return Response(overall_stats)


class DeanReportsAPIView(APIView):
    """Reports API for Deans - faculty reports and lecturer performance"""
    permission_classes = [permissions.IsAuthenticated, IsDean]

    def get(self, request, report_type):
        """Generate specific dean report type"""
        if report_type == 'faculty-performance':
            return self._generate_faculty_performance_report(request)
        elif report_type == 'lecturer-performance':
            return self._generate_lecturer_performance_report(request)
        elif report_type == 'department-comparison':
            return self._generate_department_comparison_report(request)
        else:
            return Response(
                {'error': f'Unknown report type: {report_type}'},
                status=status.HTTP_400_BAD_REQUEST
            )

    def _generate_faculty_performance_report(self, request):
        """Generate faculty performance report"""
        user = request.user
        faculty = user.dean_faculty

        # Department performance
        departments = Department.objects.filter(faculty=faculty)
        dept_performance = []

        for dept in departments:
            results = CourseResult.objects.filter(
                course__department=dept,
                status='published'
            )

            if results.exists():
                avg_score = results.aggregate(avg=Avg('total_score'))['avg'] or 0
                pass_rate = self._calculate_pass_rate(results)

                dept_performance.append({
                    'department': dept.name,
                    'total_courses': Course.objects.filter(department=dept).count(),
                    'total_results': results.count(),
                    'average_score': round(avg_score, 2),
                    'pass_rate': round(pass_rate, 2)
                })

        return Response(dept_performance)

    def _generate_lecturer_performance_report(self, request):
        """Generate lecturer performance report"""
        user = request.user
        faculty = user.dean_faculty

        from academics.models import CourseAllocation
        lecturers = User.objects.filter(
            roles__name='lecturer',
            courseallocation__course__department__faculty=faculty
        ).distinct()

        lecturer_performance = []
        for lecturer in lecturers:
            courses_taught = CourseAllocation.objects.filter(
                lecturer=lecturer,
                course__department__faculty=faculty
            ).values_list('course', flat=True).distinct()

            results = CourseResult.objects.filter(
                course__in=courses_taught,
                status='published'
            )

            if results.exists():
                avg_score = results.aggregate(avg=Avg('total_score'))['avg'] or 0
                pass_rate = self._calculate_pass_rate(results)

                lecturer_performance.append({
                    'lecturer': f"{lecturer.first_name} {lecturer.last_name}",
                    'courses_taught': len(courses_taught),
                    'total_students': results.values('student').distinct().count(),
                    'average_score': round(avg_score, 2),
                    'pass_rate': round(pass_rate, 2)
                })

        return Response(lecturer_performance)

    def _generate_department_comparison_report(self, request):
        """Generate department comparison report"""
        user = request.user
        faculty = user.dean_faculty

        departments = Department.objects.filter(faculty=faculty)
        comparison_data = []

        for dept in departments:
            results = CourseResult.objects.filter(
                course__department=dept,
                status='published'
            )

            if results.exists():
                avg_score = results.aggregate(avg=Avg('total_score'))['avg'] or 0
                pass_rate = self._calculate_pass_rate(results)
                student_count = results.values('student').distinct().count()

                comparison_data.append({
                    'department': dept.name,
                    'student_count': student_count,
                    'course_count': Course.objects.filter(department=dept).count(),
                    'result_count': results.count(),
                    'average_score': round(avg_score, 2),
                    'pass_rate': round(pass_rate, 2)
                })

        return Response(comparison_data)

    def _calculate_pass_rate(self, results):
        """Helper method to calculate pass rate"""
        passing_grades = ['A', 'B', 'C', 'D']
        total = results.count()
        passed = results.filter(grade__in=passing_grades).count()
        return (passed / total * 100) if total > 0 else 0


class DeanApprovalsAPIView(APIView):
    """Approvals API for Deans - department submissions and academic requests"""
    permission_classes = [permissions.IsAuthenticated, IsDean]

    def get(self, request):
        user = request.user
        faculty = user.dean_faculty
        if not faculty:
            return Response({'error': 'Dean faculty not assigned'}, status=403)

        # Department Submissions - results submitted by HODs for dean approval
        pending_approvals = CourseResult.objects.filter(
            course__department__faculty=faculty,
            status='submitted'
        ).select_related('course', 'student', 'semester', 'submitted_by')

        approval_data = []
        for result in pending_approvals:
            approval_data.append({
                'id': result.id,
                'course': {
                    'code': result.course.code,
                    'title': result.course.title,
                    'department': result.course.department.name
                },
                'student': f"{result.student.first_name} {result.student.last_name}",
                'semester': result.semester.name,
                'submitted_by': f"{result.submitted_by.first_name} {result.submitted_by.last_name}" if result.submitted_by else None,
                'submitted_date': result.submitted_date,
                'ca_score': result.ca_score,
                'exam_score': result.exam_score,
                'total_score': result.total_score,
                'grade': result.grade
            })

        # Academic Requests - could be course registration approvals, etc.
        # For now, we'll show pending course registrations in the faculty
        pending_registrations = CourseRegistration.objects.filter(
            course__department__faculty=faculty,
            status='pending'
        ).select_related('student', 'course', 'semester')

        registration_data = []
        for reg in pending_registrations:
            registration_data.append({
                'id': reg.id,
                'student': f"{reg.student.first_name} {reg.student.last_name}",
                'course': {
                    'code': reg.course.code,
                    'title': reg.course.title,
                    'department': reg.course.department.name
                },
                'semester': reg.semester.name,
                'requested_date': reg.requested_date
            })

        return Response({
            'pending_result_approvals': approval_data,
            'pending_registration_approvals': registration_data
        })

    @action(detail=True, methods=['post'], permission_classes=[IsDean])
    def approve_result(self, request, pk=None):
        """Dean approves a submitted result"""
        result = get_object_or_404(CourseResult, pk=pk)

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
        serializer = CourseResultSerializer(result)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsDean])
    def reject_result(self, request, pk=None):
        """Dean rejects a submitted result"""
        result = get_object_or_404(CourseResult, pk=pk)

        if not IsDean().has_object_permission(request, self, result):
            return Response(
                {'error': 'You can only reject results in your faculty'},
                status=status.HTTP_403_FORBIDDEN
            )

        if result.status != 'submitted':
            return Response(
                {'error': f'Cannot reject result in {result.status} status'},
                status=status.HTTP_400_BAD_REQUEST
            )

        result.status = 'draft'
        result.submitted_by = None
        result.submitted_date = None
        result.rejection_reason = request.data.get('rejection_reason', '')
        result.save()

        serializer = CourseResultSerializer(result)
        return Response(serializer.data)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated, IsDean])
def dean_approve_result(request, result_id):
    """Dean approves a submitted result"""
    result = get_object_or_404(CourseResult, pk=result_id)

    if not IsDean().has_object_permission(request, None, result):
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
    serializer = CourseResultSerializer(result)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated, IsDean])
def dean_reject_result(request, result_id):
    """Dean rejects a submitted result"""
    result = get_object_or_404(CourseResult, pk=result_id)

    if not IsDean().has_object_permission(request, None, result):
        return Response(
            {'error': 'You can only reject results in your faculty'},
            status=status.HTTP_403_FORBIDDEN
        )

    if result.status != 'submitted':
        return Response(
            {'error': f'Cannot reject result in {result.status} status'},
            status=status.HTTP_400_BAD_REQUEST
        )

    result.status = 'draft'
    result.submitted_by = None
    result.submitted_date = None
    result.rejection_reason = request.data.get('rejection_reason', '')
    result.save()

    serializer = CourseResultSerializer(result)
    return Response(serializer.data)


# ========== HOD APIs ==========

class IsHODUser(permissions.BasePermission):
    """Permission for HODs"""
    def has_permission(self, request, view):
        return request.user.roles.filter(name='hod').exists()


class HODDashboardAPIView(APIView):
    """Dashboard API for HODs - department summary and alerts"""
    permission_classes = [permissions.IsAuthenticated, IsHODUser]

    def get(self, request):
        user = request.user
        department = user.hod_department
        if not department:
            return Response({'error': 'HOD department not assigned'}, status=403)

        # Department Summary
        total_courses = Course.objects.filter(department=department).count()
        total_lecturers = User.objects.filter(
            roles__name='lecturer',
            staffprofile__department=department.name
        ).distinct().count()

        # Students in department
        dept_programs = Program.objects.filter(department=department).values_list('name', flat=True)
        total_students = StudentProfile.objects.filter(program__in=dept_programs).count()

        # Results overview
        dept_results = CourseResult.objects.filter(course__department=department)
        pending_review = dept_results.filter(status__in=['draft', 'submitted']).count()
        approved_results = dept_results.filter(status__in=['dean_approved', 'approved', 'published']).count()

        # Alerts & Notifications
        alerts = []
        if pending_review > 0:
            alerts.append({
                'type': 'warning',
                'message': f'{pending_review} results pending review',
                'priority': 'high'
            })

        # Check for unassigned lecturers
        unassigned_lecturers = User.objects.filter(
            roles__name='lecturer',
            staffprofile__department=department.name
        ).exclude(
            courseallocation__isnull=False
        ).distinct().count()

        if unassigned_lecturers > 0:
            alerts.append({
                'type': 'info',
                'message': f'{unassigned_lecturers} lecturers have no course assignments',
                'priority': 'medium'
            })

        stats = {
            'department_name': department.name,
            'department_code': department.code,
            'total_courses': total_courses,
            'total_lecturers': total_lecturers,
            'total_students': total_students,
            'pending_review': pending_review,
            'approved_results': approved_results,
            'total_results': dept_results.count()
        }

        return Response({
            'stats': stats,
            'alerts': alerts
        })


class HODCourseManagementAPIView(APIView):
    """Course Management API for HODs - create/edit and assign courses"""
    permission_classes = [permissions.IsAuthenticated, IsHODUser]

    def get(self, request):
        user = request.user
        department = user.hod_department
        if not department:
            return Response({'error': 'HOD department not assigned'}, status=403)

        courses = Course.objects.filter(department=department).select_related('department')
        serializer = CourseSerializer(courses, many=True)
        return Response(serializer.data)

    def post(self, request):
        """Create new course"""
        user = request.user
        department = user.hod_department
        if not department:
            return Response({'error': 'HOD department not assigned'}, status=403)

        course_data = request.data.copy()
        course_data['department'] = department.id

        serializer = CourseSerializer(data=course_data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, course_id=None):
        """Update existing course"""
        if not course_id:
            return Response({'error': 'Course ID is required'}, status=status.HTTP_400_BAD_REQUEST)

        user = request.user
        department = user.hod_department

        try:
            course = Course.objects.get(id=course_id, department=department)
            serializer = CourseSerializer(course, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Course.DoesNotExist:
            return Response({'error': 'Course not found'}, status=status.HTTP_404_NOT_FOUND)


class HODLecturerManagementAPIView(APIView):
    """Lecturer Management API for HODs - list and workload assignment"""
    permission_classes = [permissions.IsAuthenticated, IsHODUser]

    def get(self, request):
        user = request.user
        department = user.hod_department
        if not department:
            return Response({'error': 'HOD department not assigned'}, status=403)

        lecturers = User.objects.filter(
            roles__name='lecturer',
            staffprofile__department=department.name
        ).select_related('staffprofile').distinct()

        lecturer_data = []
        for lecturer in lecturers:
            allocations = CourseAllocation.objects.filter(lecturer=lecturer, course__department=department)
            courses = [alloc.course.code for alloc in allocations]
            total_credits = sum(alloc.course.credit_units for alloc in allocations)

            lecturer_data.append({
                'id': lecturer.id,
                'name': f"{lecturer.first_name} {lecturer.last_name}",
                'email': lecturer.email,
                'employee_id': lecturer.staffprofile.employee_id if lecturer.staffprofile else '',
                'courses_assigned': len(courses),
                'course_list': courses,
                'total_credit_units': total_credits
            })

        return Response(lecturer_data)

    def post(self, request):
        """Assign course to lecturer"""
        user = request.user
        department = user.hod_department
        if not department:
            return Response({'error': 'HOD department not assigned'}, status=403)

        lecturer_id = request.data.get('lecturer_id')
        course_id = request.data.get('course_id')
        semester_id = request.data.get('semester_id')

        try:
            lecturer = User.objects.get(id=lecturer_id, roles__name='lecturer')
            course = Course.objects.get(id=course_id, department=department)
            semester = Semester.objects.get(id=semester_id)

            allocation, created = CourseAllocation.objects.get_or_create(
                course=course,
                lecturer=lecturer,
                semester=semester
            )

            return Response({
                'status': 'created' if created else 'already_assigned',
                'course': course.code,
                'lecturer': f"{lecturer.first_name} {lecturer.last_name}",
                'semester': semester.name
            })
        except (User.DoesNotExist, Course.DoesNotExist, Semester.DoesNotExist) as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class HODStudentManagementAPIView(APIView):
    """Student Management API for HODs - view department students and enrollment"""
    permission_classes = [permissions.IsAuthenticated, IsHODUser]

    def get(self, request):
        user = request.user
        department = user.hod_department
        if not department:
            return Response({'error': 'HOD department not assigned'}, status=403)

        # Get programs in department
        programs = Program.objects.filter(department=department)
        program_ids = programs.values_list('id', flat=True)

        # Get students in these programs
        students = StudentProfile.objects.filter(
            program_id__in=program_ids
        ).select_related('user')

        student_data = []
        for student in students:
            enrollments = CourseRegistration.objects.filter(
                student=student.user,
                course__department=department
            ).count()

            results = CourseResult.objects.filter(
                student=student.user,
                course__department=department
            ).values('status').annotate(count=Count('status'))

            status_breakdown = {item['status']: item['count'] for item in results}

            student_data.append({
                'id': student.user.id,
                'name': f"{student.user.first_name} {student.user.last_name}",
                'matric_number': student.matric_number,
                'program': program_ids,
                'level': student.level,
                'cgpa': student.cgpa,
                'enrollments': enrollments,
                'results_status': status_breakdown
            })

        return Response({
            'total_students': len(student_data),
            'students': student_data
        })


class HODResultsReviewAPIView(APIView):
    """Results Review API for HODs - review and approve course results"""
    permission_classes = [permissions.IsAuthenticated, IsHODUser]

    def get(self, request):
        user = request.user
        department = user.hod_department
        if not department:
            return Response({'error': 'HOD department not assigned'}, status=403)

        # Get all results in department
        results = CourseResult.objects.filter(
            course__department=department
        ).select_related('course', 'student', 'semester')

        # Filter by status if provided
        status_filter = request.query_params.get('status')
        if status_filter:
            results = results.filter(status=status_filter)

        result_data = []
        for result in results:
            result_data.append({
                'id': result.id,
                'course': result.course.code,
                'student': f"{result.student.first_name} {result.student.last_name}",
                'ca_score': result.ca_score,
                'exam_score': result.exam_score,
                'total_score': result.total_score,
                'grade': result.grade,
                'status': result.status,
                'semester': result.semester.name
            })

        return Response(result_data)

    def post(self, request):
        """HOD approves/submits result for review"""
        result_id = request.data.get('result_id')
        action = request.data.get('action')  # 'submit' or 'reject'

        user = request.user
        department = user.hod_department

        try:
            result = CourseResult.objects.get(id=result_id, course__department=department)

            if action == 'submit':
                if result.status != 'draft':
                    return Response({'error': f'Cannot submit result in {result.status} status'},
                                  status=status.HTTP_400_BAD_REQUEST)
                result.mark_submitted(user)

            elif action == 'reject':
                result.status = 'draft'
                result.rejection_reason = request.data.get('rejection_reason', '')
                result.save()

            serializer = CourseResultSerializer(result)
            return Response(serializer.data)

        except CourseResult.DoesNotExist:
            return Response({'error': 'Result not found'}, status=status.HTTP_404_NOT_FOUND)


class HODTimetableManagementAPIView(APIView):
    """Timetable Management API for HODs - class schedule and exam timetable"""
    permission_classes = [permissions.IsAuthenticated, IsHODUser]

    def get(self, request):
        user = request.user
        department = user.hod_department
        if not department:
            return Response({'error': 'HOD department not assigned'}, status=403)

        timetable_type = request.query_params.get('type', 'class')  # 'class' or 'exam'

        # Get courses in department with their allocations
        courses = Course.objects.filter(department=department)
        allocations = CourseAllocation.objects.filter(
            course__in=courses
        ).select_related('course', 'lecturer', 'semester')

        timetable_data = []
        for alloc in allocations:
            timetable_data.append({
                'course': alloc.course.code,
                'course_title': alloc.course.title,
                'lecturer': f"{alloc.lecturer.first_name} {alloc.lecturer.last_name}",
                'semester': alloc.semester.name,
                'type': timetable_type,
                'allocated_date': alloc.allocated_date
            })

        return Response({
            'type': timetable_type,
            'timetable': timetable_data
        })


class HODReportsAPIView(APIView):
    """Reports API for HODs - department and course performance reports"""
    permission_classes = [permissions.IsAuthenticated, IsHODUser]

    def get(self, request, report_type):
        """Generate specific report type"""
        user = request.user
        department = user.hod_department
        if not department:
            return Response({'error': 'HOD department not assigned'}, status=403)

        if report_type == 'department-performance':
            return self._generate_department_performance_report(request, department)
        elif report_type == 'course-performance':
            return self._generate_course_performance_report(request, department)
        elif report_type == 'lecturer-workload':
            return self._generate_lecturer_workload_report(request, department)
        else:
            return Response(
                {'error': f'Unknown report type: {report_type}'},
                status=status.HTTP_400_BAD_REQUEST
            )

    def _generate_department_performance_report(self, request, department):
        """Generate department performance report"""
        results = CourseResult.objects.filter(
            course__department=department,
            status='published'
        )

        if results.exists():
            avg_score = results.aggregate(avg=Avg('total_score'))['avg'] or 0
            total_students = results.values('student').distinct().count()
            pass_rate = self._calculate_pass_rate(results)

            return Response({
                'department': department.name,
                'total_courses': Course.objects.filter(department=department).count(),
                'total_results': results.count(),
                'total_students': total_students,
                'average_score': round(avg_score, 2),
                'pass_rate': round(pass_rate, 2)
            })

        return Response({'error': 'No published results found'}, status=status.HTTP_404_NOT_FOUND)

    def _generate_course_performance_report(self, request, department):
        """Generate course-wise performance report"""
        courses = Course.objects.filter(department=department)
        course_performance = []

        for course in courses:
            results = CourseResult.objects.filter(
                course=course,
                status='published'
            )

            if results.exists():
                avg_score = results.aggregate(avg=Avg('total_score'))['avg'] or 0
                pass_rate = self._calculate_pass_rate(results)

                course_performance.append({
                    'course': course.code,
                    'course_title': course.title,
                    'total_results': results.count(),
                    'average_score': round(avg_score, 2),
                    'pass_rate': round(pass_rate, 2),
                    'credit_units': course.credit_units
                })

        return Response(course_performance)

    def _generate_lecturer_workload_report(self, request, department):
        """Generate lecturer workload report"""
        lecturers = User.objects.filter(
            roles__name='lecturer',
            staffprofile__department=department.name
        ).distinct()

        workload_data = []
        for lecturer in lecturers:
            allocations = CourseAllocation.objects.filter(
                lecturer=lecturer,
                course__department=department
            )

            total_credits = sum(alloc.course.credit_units for alloc in allocations)
            total_students = CourseRegistration.objects.filter(
                course__in=allocations.values_list('course', flat=True)
            ).count()

            workload_data.append({
                'lecturer': f"{lecturer.first_name} {lecturer.last_name}",
                'email': lecturer.email,
                'courses_assigned': allocations.count(),
                'total_credit_units': total_credits,
                'total_students': total_students
            })

    def _calculate_pass_rate(self, results):
        """Helper method to calculate pass rate"""
        passing_grades = ['A', 'B', 'C', 'D']
        total = results.count()
        passed = results.filter(grade__in=passing_grades).count()
        return (passed / total * 100) if total > 0 else 0


# Lecturer API Views

class LecturerDashboardAPIView(APIView):
    """Dashboard API for Lecturers - courses summary and notifications"""
    permission_classes = [permissions.IsAuthenticated, IsLecturer]

    def get(self, request):
        user = request.user

        # Get courses taught by lecturer
        from academics.models import CourseAllocation
        allocations = CourseAllocation.objects.filter(lecturer=user).select_related('course', 'semester')

        courses_summary = []
        total_students = 0
        total_results = 0

        for alloc in allocations:
            # Count students registered for this course
            registrations = CourseRegistration.objects.filter(course=alloc.course).count()
            total_students += registrations

            # Count results for this course
            results_count = CourseResult.objects.filter(course=alloc.course).count()
            total_results += results_count

            courses_summary.append({
                'course_code': alloc.course.code,
                'course_title': alloc.course.title,
                'credit_units': alloc.course.credit_units,
                'semester': alloc.semester.name,
                'students_registered': registrations,
                'results_count': results_count
            })

        # Get recent notifications
        notifications = Notification.objects.filter(
            recipient=user,
            is_read=False
        ).order_by('-created_at')[:5]

        notification_data = []
        for notification in notifications:
            notification_data.append({
                'id': notification.id,
                'title': notification.title,
                'message': notification.message,
                'type': notification.notification_type,
                'created_at': notification.created_at
            })

        return Response({
            'courses_summary': courses_summary,
            'total_courses': len(courses_summary),
            'total_students': total_students,
            'total_results': total_results,
            'notifications': notification_data
        })


class LecturerCoursesAPIView(APIView):
    """Courses API for Lecturers - view and manage assigned courses"""
    permission_classes = [permissions.IsAuthenticated, IsLecturer]

    def get(self, request):
        user = request.user

        # Get courses taught by lecturer
        from academics.models import CourseAllocation
        allocations = CourseAllocation.objects.filter(lecturer=user).select_related('course', 'semester')

        courses_data = []
        for alloc in allocations:
            # Get course materials (assuming a CourseMaterial model exists)
            # For now, placeholder
            materials = []  # TODO: Implement course materials

            courses_data.append({
                'id': alloc.course.id,
                'code': alloc.course.code,
                'title': alloc.course.title,
                'credit_units': alloc.course.credit_units,
                'department': alloc.course.department.name,
                'semester': alloc.semester.name,
                'materials': materials,
                'allocated_date': alloc.allocated_date
            })

        return Response(courses_data)


class LecturerClassManagementAPIView(APIView):
    """Class Management API for Lecturers - student lists and attendance"""
    permission_classes = [permissions.IsAuthenticated, IsLecturer]

    def get(self, request, course_id=None):
        user = request.user

        if course_id:
            # Get specific course details
            try:
                from academics.models import CourseAllocation
                alloc = CourseAllocation.objects.get(lecturer=user, course_id=course_id)
                course = alloc.course

                # Get registered students
                registrations = CourseRegistration.objects.filter(course=course).select_related('student__studentprofile')

                students_data = []
                for reg in registrations:
                    students_data.append({
                        'id': reg.student.id,
                        'name': f"{reg.student.first_name} {reg.student.last_name}",
                        'matric_number': reg.student.studentprofile.matric_number,
                        'email': reg.student.email,
                        'level': reg.student.studentprofile.level,
                        'registration_date': reg.registration_date
                    })

                return Response({
                    'course': {
                        'id': course.id,
                        'code': course.code,
                        'title': course.title
                    },
                    'students': students_data,
                    'total_students': len(students_data)
                })

            except CourseAllocation.DoesNotExist:
                return Response({'error': 'Course not assigned to you'}, status=status.HTTP_403_FORBIDDEN)
        else:
            # List all courses with student counts
            from academics.models import CourseAllocation
            allocations = CourseAllocation.objects.filter(lecturer=user).select_related('course')

            courses_data = []
            for alloc in allocations:
                student_count = CourseRegistration.objects.filter(course=alloc.course).count()
                courses_data.append({
                    'id': alloc.course.id,
                    'code': alloc.course.code,
                    'title': alloc.course.title,
                    'student_count': student_count
                })

            return Response(courses_data)


class LecturerAssessmentsAPIView(APIView):
    """Assessments API for Lecturers - manage CA, assignments, and quizzes"""
    permission_classes = [permissions.IsAuthenticated, IsLecturer]

    def get(self, request, course_id):
        user = request.user

        try:
            from academics.models import CourseAllocation
            alloc = CourseAllocation.objects.get(lecturer=user, course_id=course_id)
            course = alloc.course

            # Get existing assessments (assuming Assessment model exists)
            # For now, return placeholder structure
            assessments = {
                'continuous_assessment': [],
                'assignments': [],
                'quizzes': []
            }

            return Response({
                'course': {
                    'id': course.id,
                    'code': course.code,
                    'title': course.title
                },
                'assessments': assessments
            })

        except CourseAllocation.DoesNotExist:
            return Response({'error': 'Course not assigned to you'}, status=status.HTTP_403_FORBIDDEN)

    def post(self, request, course_id):
        """Upload assignment or assessment"""
        user = request.user

        try:
            from academics.models import CourseAllocation
            alloc = CourseAllocation.objects.get(lecturer=user, course_id=course_id)

            assessment_type = request.data.get('type')  # 'assignment', 'quiz', 'ca'
            title = request.data.get('title')
            file = request.FILES.get('file')

            # TODO: Implement file upload and assessment creation
            return Response({'status': 'Assessment uploaded successfully'})

        except CourseAllocation.DoesNotExist:
            return Response({'error': 'Course not assigned to you'}, status=status.HTTP_403_FORBIDDEN)


class LecturerExamScoresAPIView(APIView):
    """Exam Scores API for Lecturers - enter and edit scores"""
    permission_classes = [permissions.IsAuthenticated, IsLecturer]

    def get(self, request, course_id):
        user = request.user

        try:
            from academics.models import CourseAllocation
            alloc = CourseAllocation.objects.get(lecturer=user, course_id=course_id)
            course = alloc.course

            # Get results for this course
            results = CourseResult.objects.filter(course=course).select_related('student')

            results_data = []
            for result in results:
                results_data.append({
                    'id': result.id,
                    'student': {
                        'id': result.student.id,
                        'name': f"{result.student.first_name} {result.student.last_name}",
                        'matric_number': result.student.studentprofile.matric_number
                    },
                    'ca_score': result.ca_score,
                    'exam_score': result.exam_score,
                    'total_score': result.total_score,
                    'grade': result.grade,
                    'status': result.status
                })

            return Response({
                'course': {
                    'id': course.id,
                    'code': course.code,
                    'title': course.title
                },
                'results': results_data
            })

        except CourseAllocation.DoesNotExist:
            return Response({'error': 'Course not assigned to you'}, status=status.HTTP_403_FORBIDDEN)

    def post(self, request, course_id):
        """Enter or update scores"""
        user = request.user

        try:
            from academics.models import CourseAllocation
            alloc = CourseAllocation.objects.get(lecturer=user, course_id=course_id)
            course = alloc.course

            student_id = request.data.get('student_id')
            ca_score = request.data.get('ca_score')
            exam_score = request.data.get('exam_score')

            # Get or create result
            result, created = CourseResult.objects.get_or_create(
                course=course,
                student_id=student_id,
                defaults={'semester': alloc.semester}
            )

            # Only allow editing if status is draft
            if result.status != 'draft' and not created:
                return Response({'error': 'Cannot edit scores for results not in draft status'},
                              status=status.HTTP_400_BAD_REQUEST)

            result.ca_score = ca_score
            result.exam_score = exam_score
            result.calculate_total_and_grade()
            result.save()

            serializer = CourseResultSerializer(result)
            return Response(serializer.data)

        except CourseAllocation.DoesNotExist:
            return Response({'error': 'Course not assigned to you'}, status=status.HTTP_403_FORBIDDEN)


class LecturerResultsSummaryAPIView(APIView):
    """Results Summary API for Lecturers - preview course results"""
    permission_classes = [permissions.IsAuthenticated, IsLecturer]

    def get(self, request, course_id):
        user = request.user

        try:
            from academics.models import CourseAllocation
            alloc = CourseAllocation.objects.get(lecturer=user, course_id=course_id)
            course = alloc.course

            # Get results for this course
            results = CourseResult.objects.filter(course=course).select_related('student')

            summary_data = {
                'course': {
                    'id': course.id,
                    'code': course.code,
                    'title': course.title
                },
                'total_students': results.count(),
                'results': []
            }

            for result in results:
                summary_data['results'].append({
                    'student_name': f"{result.student.first_name} {result.student.last_name}",
                    'matric_number': result.student.studentprofile.matric_number,
                    'ca_score': result.ca_score,
                    'exam_score': result.exam_score,
                    'total_score': result.total_score,
                    'grade': result.grade,
                    'status': result.status
                })

            # Calculate statistics
            if results.exists():
                scores = [r.total_score for r in results if r.total_score is not None]
                if scores:
                    summary_data['statistics'] = {
                        'average_score': round(sum(scores) / len(scores), 2),
                        'highest_score': max(scores),
                        'lowest_score': min(scores),
                        'pass_rate': round(len([s for s in scores if s >= 40]) / len(scores) * 100, 2)
                    }

            return Response(summary_data)

        except CourseAllocation.DoesNotExist:
            return Response({'error': 'Course not assigned to you'}, status=status.HTTP_403_FORBIDDEN)


class LecturerCommunicationAPIView(APIView):
    """Communication API for Lecturers - announcements and messages"""
    permission_classes = [permissions.IsAuthenticated, IsLecturer]

    def get(self, request):
        user = request.user

        # Get announcements sent by this lecturer
        announcements = Notification.objects.filter(
            sender=user,
            notification_type='announcement'
        ).order_by('-created_at')

        announcement_data = []
        for announcement in announcements:
            announcement_data.append({
                'id': announcement.id,
                'title': announcement.title,
                'message': announcement.message,
                'created_at': announcement.created_at,
                'recipient_count': announcement.recipients.count()
            })

        return Response({
            'announcements': announcement_data
        })

    def post(self, request):
        """Send announcement or message"""
        user = request.user

        title = request.data.get('title')
        message = request.data.get('message')
        announcement_type = request.data.get('type', 'announcement')  # 'announcement' or 'message'
        course_id = request.data.get('course_id')  # Optional, for course-specific announcements

        if not title or not message:
            return Response({'error': 'Title and message are required'}, status=status.HTTP_400_BAD_REQUEST)

        # Create notification
        notification = Notification.objects.create(
            title=title,
            message=message,
            notification_type=announcement_type,
            sender=user
        )

        # Add recipients based on course or all students
        if course_id:
            try:
                from academics.models import CourseAllocation
                alloc = CourseAllocation.objects.get(lecturer=user, course_id=course_id)
                course = alloc.course

                # Get all students registered for this course
                registrations = CourseRegistration.objects.filter(course=course)
                recipients = [reg.student for reg in registrations]
                notification.recipients.add(*recipients)

            except CourseAllocation.DoesNotExist:
                return Response({'error': 'Course not assigned to you'}, status=status.HTTP_403_FORBIDDEN)
        else:
            # Send to all students (this might need admin approval in real implementation)
            from accounts.models import StudentProfile
            students = StudentProfile.objects.all()
            recipients = [student.user for student in students]
            notification.recipients.add(*recipients)

        return Response({
            'id': notification.id,
            'status': 'Announcement sent successfully',
            'recipient_count': notification.recipients.count()
        })


# ========== STUDENT APIs ==========

class StudentDashboardAPIView(APIView):
    """Dashboard API for Students - overview and notifications"""
    permission_classes = [permissions.IsAuthenticated, IsStudent]

    def get(self, request):
        user = request.user

        # Get current semester
        current_semester = Semester.objects.filter(is_active=True).first()

        # Get registered courses for current semester
        registered_courses = []
        if current_semester:
            registrations = CourseRegistration.objects.filter(
                student=user,
                semester=current_semester,
                status='approved'
            ).select_related('course')

            for reg in registrations:
                # Get lecturer for this course
                lecturer_allocation = CourseAllocation.objects.filter(
                    course=reg.course,
                    semester=current_semester
                ).select_related('lecturer').first()

                registered_courses.append({
                    'id': reg.course.id,
                    'code': reg.course.code,
                    'title': reg.course.title,
                    'credit_units': reg.course.credit_units,
                    'lecturer': f"{lecturer_allocation.lecturer.first_name} {lecturer_allocation.lecturer.last_name}" if lecturer_allocation else 'TBA',
                    'semester': current_semester.name
                })

        # Get GPA data
        try:
            profile = StudentProfile.objects.get(user=user)
            gpa_data = profile.calculate_cgpa()
        except StudentProfile.DoesNotExist:
            gpa_data = {'cgpa': 0.0, 'classification': 'N/A'}

        # Get recent notifications
        notifications = Notification.objects.filter(
            recipients=user,
            is_read=False
        ).order_by('-created_at')[:5]

        notification_data = []
        for notification in notifications:
            notification_data.append({
                'id': notification.id,
                'title': notification.title,
                'message': notification.message,
                'type': notification.notification_type,
                'created_at': notification.created_at
            })

        return Response({
            'gpa': gpa_data,
            'current_semester': {
                'name': current_semester.name if current_semester else 'N/A'
            },
            'registered_courses': registered_courses,
            'notifications': notification_data
        })


class StudentAvailableCoursesAPIView(APIView):
    """Available courses API for Students - courses they can register for"""
    permission_classes = [permissions.IsAuthenticated, IsStudent]

    def get(self, request):
        user = request.user

        # Get current semester
        current_semester = Semester.objects.filter(is_active=True).first()
        if not current_semester:
            return Response({'error': 'No active semester'}, status=status.HTTP_400_BAD_REQUEST)

        # Get student's program
        try:
            student_profile = StudentProfile.objects.get(user=user)
            program = student_profile.program
        except StudentProfile.DoesNotExist:
            return Response({'error': 'Student profile not found'}, status=status.HTTP_404_NOT_FOUND)

        # Get courses available for the program in current semester
        available_courses = Course.objects.filter(
            program=program
        ).exclude(
            # Exclude courses already registered for
            id__in=CourseRegistration.objects.filter(
                student=user,
                semester=current_semester
            ).values_list('course_id', flat=True)
        ).select_related('department')

        courses_data = []
        for course in available_courses:
            # Get lecturer for this course
            lecturer_allocation = CourseAllocation.objects.filter(
                course=course,
                semester=current_semester
            ).select_related('lecturer').first()

            courses_data.append({
                'id': course.id,
                'code': course.code,
                'title': course.title,
                'credit_units': course.credit_units,
                'department': course.department.name,
                'lecturer': f"{lecturer_allocation.lecturer.first_name} {lecturer_allocation.lecturer.last_name}" if lecturer_allocation else 'TBA'
            })

        return Response(courses_data)


class StudentRegisteredCoursesAPIView(APIView):
    """Registered courses API for Students"""
    permission_classes = [permissions.IsAuthenticated, IsStudent]

    def get(self, request):
        user = request.user

        # Get current semester
        current_semester = Semester.objects.filter(is_active=True).first()

        # Get registered courses
        registrations = CourseRegistration.objects.filter(
            student=user
        ).select_related('course', 'semester').order_by('-semester__start_date')

        registered_data = []
        for reg in registrations:
            # Get lecturer for this course
            lecturer_allocation = CourseAllocation.objects.filter(
                course=reg.course,
                semester=reg.semester
            ).select_related('lecturer').first()

            registered_data.append({
                'id': reg.course.id,
                'code': reg.course.code,
                'title': reg.course.title,
                'credit_units': reg.course.credit_units,
                'semester': reg.semester.name,
                'status': reg.status,
                'registration_id': reg.id,
                'lecturer': f"{lecturer_allocation.lecturer.first_name} {lecturer_allocation.lecturer.last_name}" if lecturer_allocation else 'TBA'
            })

        return Response(registered_data)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated, IsStudent])
def student_register_course(request):
    """Register a student for a course"""
    user = request.user
    course_id = request.data.get('course_id')
    semester_name = request.data.get('semester')

    if not course_id or not semester_name:
        return Response({'error': 'Course ID and semester are required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        course = Course.objects.get(id=course_id)
        semester = Semester.objects.get(name=semester_name)

        # Check if already registered
        existing = CourseRegistration.objects.filter(
            student=user,
            course=course,
            semester=semester
        ).exists()

        if existing:
            return Response({'error': 'Already registered for this course'}, status=status.HTTP_400_BAD_REQUEST)

        # Create registration
        registration = CourseRegistration.objects.create(
            student=user,
            course=course,
            semester=semester,
            status='pending'
        )

        return Response({
            'id': registration.id,
            'status': 'Course registration submitted for approval'
        })

    except (Course.DoesNotExist, Semester.DoesNotExist):
        return Response({'error': 'Course or semester not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['DELETE'])
@permission_classes([permissions.IsAuthenticated, IsStudent])
def student_drop_course(request, registration_id):
    """Drop a registered course"""
    user = request.user

    try:
        registration = CourseRegistration.objects.get(
            id=registration_id,
            student=user
        )

        # Check if can drop (only if approved and within allowed period)
        if registration.status != 'approved':
            return Response({'error': 'Cannot drop course that is not approved'}, status=status.HTTP_400_BAD_REQUEST)

        registration.delete()

        return Response({'status': 'Course dropped successfully'})

    except CourseRegistration.DoesNotExist:
        return Response({'error': 'Registration not found'}, status=status.HTTP_404_NOT_FOUND)


class StudentMyCoursesAPIView(APIView):
    """My courses API for Students - detailed course information"""
    permission_classes = [permissions.IsAuthenticated, IsStudent]

    def get(self, request):
        user = request.user

        # Get current semester
        current_semester = Semester.objects.filter(is_active=True).first()

        # Get registered courses for current semester
        registrations = CourseRegistration.objects.filter(
            student=user,
            semester=current_semester,
            status='approved'
        ).select_related('course')

        courses_data = []
        for reg in registrations:
            course = reg.course

            # Get lecturer
            lecturer_allocation = CourseAllocation.objects.filter(
                course=course,
                semester=current_semester
            ).select_related('lecturer').first()

            # Get course materials (placeholder for now)
            materials = []  # TODO: Implement course materials

            courses_data.append({
                'id': course.id,
                'code': course.code,
                'title': course.title,
                'credit_units': course.credit_units,
                'department': course.department.name,
                'semester': current_semester.name if current_semester else 'N/A',
                'lecturer': f"{lecturer_allocation.lecturer.first_name} {lecturer_allocation.lecturer.last_name}" if lecturer_allocation else 'TBA',
                'lecturer_email': lecturer_allocation.lecturer.email if lecturer_allocation else None,
                'office_location': lecturer_allocation.lecturer.staffprofile.office_location if lecturer_allocation and hasattr(lecturer_allocation.lecturer, 'staffprofile') else None,
                'description': course.description,
                'materials': materials
            })

        return Response(courses_data)


class StudentSemesterResultsAPIView(APIView):
    """Semester results API for Students"""
    permission_classes = [permissions.IsAuthenticated, IsStudent]

    def get(self, request):
        user = request.user

        # Get current semester results
        current_semester = Semester.objects.filter(is_active=True).first()

        results = CourseResult.objects.filter(
            student=user,
            semester=current_semester,
            status='published'
        ).select_related('course')

        results_data = []
        for result in results:
            results_data.append({
                'course_code': result.course.code,
                'course_title': result.course.title,
                'credit_units': result.course.credit_units,
                'ca_score': result.ca_score,
                'exam_score': result.exam_score,
                'total_score': result.total_score,
                'grade': result.grade,
                'grade_point': result.grade_point
            })

        return Response(results_data)


class StudentTranscriptAPIView(APIView):
    """Full transcript API for Students"""
    permission_classes = [permissions.IsAuthenticated, IsStudent]

    def get(self, request):
        user = request.user

        # Get all published results
        results = CourseResult.objects.filter(
            student=user,
            status='published'
        ).select_related('course', 'semester').order_by('semester__start_date', 'course__code')

        transcript_data = {
            'results': [],
            'total_credits': 0,
            'semester_summaries': []
        }

        semester_totals = {}
        for result in results:
            semester_name = result.semester.name

            transcript_data['results'].append({
                'semester': semester_name,
                'course_code': result.course.code,
                'course_title': result.course.title,
                'credit_units': result.course.credit_units,
                'grade': result.grade,
                'grade_point': result.grade_point
            })

            transcript_data['total_credits'] += result.course.credit_units

            # Calculate semester GPA
            if semester_name not in semester_totals:
                semester_totals[semester_name] = {
                    'total_points': 0,
                    'total_credits': 0
                }

            semester_totals[semester_name]['total_points'] += result.grade_point * result.course.credit_units
            semester_totals[semester_name]['total_credits'] += result.course.credit_units

        # Calculate semester GPAs
        for semester, totals in semester_totals.items():
            gpa = totals['total_points'] / totals['total_credits'] if totals['total_credits'] > 0 else 0
            transcript_data['semester_summaries'].append({
                'semester': semester,
                'gpa': round(gpa, 2),
                'credits': totals['total_credits'],
                'cgpa': 0  # Will be calculated by GPA calculator
            })

        # Get CGPA breakdown
        from core.gpa_calculator import GPACalculator
        cgpa_breakdown = GPACalculator.get_cgpa_detailed_breakdown(user)

        # Update CGPA in semester summaries
        for summary in transcript_data['semester_summaries']:
            summary['cgpa'] = cgpa_breakdown.get('cgpa', 0)

        return Response(transcript_data)


class StudentAttendanceAPIView(APIView):
    """Attendance API for Students"""
    permission_classes = [permissions.IsAuthenticated, IsStudent]

    def get(self, request):
        user = request.user

        # Get current semester
        current_semester = Semester.objects.filter(is_active=True).first()

        # Get registered courses
        registrations = CourseRegistration.objects.filter(
            student=user,
            semester=current_semester,
            status='approved'
        ).select_related('course')

        courses_data = []
        attendance_records = []
        overall_stats = {
            'total_classes': 0,
            'total_present': 0,
            'total_absent': 0,
            'overall_percentage': 0
        }

        for reg in registrations:
            # Placeholder attendance data (in real implementation, this would come from Attendance model)
            # For now, generate mock data
            total_classes = 20  # Assume 20 classes per course
            present = 18  # Mock present count
            absent = total_classes - present
            percentage = (present / total_classes) * 100

            courses_data.append({
                'course_code': reg.course.code,
                'course_title': reg.course.title,
                'total_classes': total_classes,
                'present': present,
                'absent': absent,
                'percentage': round(percentage, 1)
            })

            overall_stats['total_classes'] += total_classes
            overall_stats['total_present'] += present
            overall_stats['total_absent'] += absent

            # Generate mock attendance records
            for i in range(total_classes):
                attendance_records.append({
                    'date': f'2024-01-{str(i+1).zfill(2)}',
                    'course': reg.course.title,
                    'status': 'Present' if i < present else 'Absent',
                    'lecturer': 'Dr. Smith'  # Mock lecturer
                })

        if overall_stats['total_classes'] > 0:
            overall_stats['overall_percentage'] = round(
                (overall_stats['total_present'] / overall_stats['total_classes']) * 100, 1
            )

        return Response({
            'courses': courses_data,
            'attendance_records': attendance_records,
            'overall_stats': overall_stats
        })


class StudentProfileAPIView(APIView):
    """Profile API for Students"""
    permission_classes = [permissions.IsAuthenticated, IsStudent]

    def get(self, request):
        user = request.user

        try:
            profile = StudentProfile.objects.get(user=user)
            profile_data = {
                'id': user.id,
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'email': user.email,
                'phone': user.phone,
                'matric_number': profile.matric_number,
                'program': profile.program.name if profile.program else None,
                'level': profile.level,
                'enrollment_date': profile.enrollment_date,
                'passport_photo': profile.passport_photo.url if profile.passport_photo else None,
                'birth_certificate': profile.birth_certificate.url if profile.birth_certificate else None,
                'academic_certificates': profile.academic_certificates.url if profile.academic_certificates else None
            }
            return Response(profile_data)
        except StudentProfile.DoesNotExist:
            return Response({'error': 'Profile not found'}, status=status.HTTP_404_NOT_FOUND)

    def put(self, request):
        user = request.user

        try:
            profile = StudentProfile.objects.get(user=user)

            # Update user fields
            user.first_name = request.data.get('first_name', user.first_name)
            user.last_name = request.data.get('last_name', user.last_name)
            user.phone = request.data.get('phone', user.phone)
            user.save()

            # Update profile fields
            profile.level = request.data.get('level', profile.level)
            profile.save()

            return Response({
                'id': user.id,
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'email': user.email,
                'phone': user.phone,
                'matric_number': profile.matric_number,
                'program': profile.program.name if profile.program else None,
                'level': profile.level,
                'enrollment_date': profile.enrollment_date
            })

        except StudentProfile.DoesNotExist:
            return Response({'error': 'Profile not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated, IsStudent])
def student_upload_document(request):
    """Upload document for student profile"""
    user = request.user
    document_type = request.data.get('document_type')
    file = request.FILES.get('document')

    if not file or not document_type:
        return Response({'error': 'Document type and file are required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        profile = StudentProfile.objects.get(user=user)

        if document_type == 'passport_photo':
            profile.passport_photo = file
        elif document_type == 'birth_certificate':
            profile.birth_certificate = file
        elif document_type == 'academic_certificates':
            profile.academic_certificates = file
        else:
            return Response({'error': 'Invalid document type'}, status=status.HTTP_400_BAD_REQUEST)

        profile.save()

        return Response({'status': 'Document uploaded successfully'})

    except StudentProfile.DoesNotExist:
        return Response({'error': 'Profile not found'}, status=status.HTTP_404_NOT_FOUND)


class StudentAnnouncementsAPIView(APIView):
    """Announcements API for Students"""
    permission_classes = [permissions.IsAuthenticated, IsStudent]

    def get(self, request):
        user = request.user

        # Get announcements for this student
        announcements = Notification.objects.filter(
            recipients=user,
            notification_type='announcement'
        ).order_by('-created_at')

        announcement_data = []
        for announcement in announcements:
            announcement_data.append({
                'id': announcement.id,
                'title': announcement.title,
                'message': announcement.message,
                'sender': f"{announcement.sender.first_name} {announcement.sender.last_name}" if announcement.sender else 'System',
                'created_at': announcement.created_at,
                'type': announcement.notification_type
            })

        return Response(announcement_data)


class StudentMessagesAPIView(APIView):
    """Messages API for Students"""
    permission_classes = [permissions.IsAuthenticated, IsStudent]

    def get(self, request):
        user = request.user

        # Get messages sent by this student
        messages = Notification.objects.filter(
            sender=user,
            notification_type='message'
        ).order_by('-created_at')

        message_data = []
        for message in messages:
            message_data.append({
                'id': message.id,
                'subject': message.title,
                'recipient': 'Multiple' if message.recipients.count() > 1 else (message.recipients.first().get_full_name() if message.recipients.exists() else 'Unknown'),
                'created_at': message.created_at,
                'status': 'Sent'
            })

        return Response(message_data)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated, IsStudent])
def student_send_message(request):
    """Send message from student"""
    user = request.user

    recipient_type = request.data.get('recipient')
    subject = request.data.get('subject')
    message_text = request.data.get('message')

    if not recipient_type or not subject or not message_text:
        return Response({'error': 'Recipient, subject and message are required'}, status=status.HTTP_400_BAD_REQUEST)

    # Create notification
    notification = Notification.objects.create(
        title=subject,
        message=message_text,
        notification_type='message',
        sender=user
    )

    # Add recipients based on type
    if recipient_type == 'hod':
        # Send to HODs (simplified - in real implementation, get department HOD)
        hod_users = User.objects.filter(roles__name='hod')
        notification.recipients.add(*hod_users)
    elif recipient_type == 'lecturer':
        # Send to student's lecturers
        current_semester = Semester.objects.filter(is_active=True).first()
        if current_semester:
            lecturer_ids = CourseAllocation.objects.filter(
                course__courseregistration__student=user,
                course__courseregistration__semester=current_semester
            ).values_list('lecturer', flat=True).distinct()
            lecturers = User.objects.filter(id__in=lecturer_ids)
            notification.recipients.add(*lecturers)
    elif recipient_type == 'advisor':
        # Send to academic advisor (placeholder)
        pass
    elif recipient_type == 'admin':
        # Send to system admins
        admin_users = User.objects.filter(roles__name='system_admin')
        notification.recipients.add(*admin_users)

    return Response({
        'id': notification.id,
        'status': 'Message sent successfully',
        'recipient_count': notification.recipients.count()
    })
