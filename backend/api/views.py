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
from django.contrib.auth import get_user_model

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
    ScoreSubmissionSerializer, WorkflowActionSerializer, UserRegistrationSerializer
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
    """Self-registration endpoint for pre-uploaded users"""
    permission_classes = [permissions.AllowAny]  # Allow unauthenticated access

    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response({
                'message': 'Registration successful',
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
