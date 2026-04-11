"""
API URL Configuration for SLUGHUB Grading System
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from . import views

# Create a router and register our viewsets with it
router = DefaultRouter()
router.register(r'course-results', views.CourseResultViewSet, basename='courseresult')
router.register(r'student-profiles', views.StudentProfileViewSet, basename='studentprofile')
router.register(r'semester-results', views.SemesterResultViewSet, basename='semesterresult')
router.register(r'university-grading-configs', views.UniversityGradingConfigViewSet, basename='universitygradingconfig')
router.register(r'universities', views.UniversityViewSet, basename='university')
router.register(r'faculties', views.FacultyViewSet, basename='faculty')
router.register(r'departments', views.DepartmentViewSet, basename='department')
router.register(r'programs', views.ProgramViewSet, basename='program')
router.register(r'academic-sessions', views.AcademicSessionViewSet, basename='academicsession')
router.register(r'courses', views.CourseViewSet, basename='course')
router.register(r'course-registrations', views.CourseRegistrationViewSet, basename='courseregistration')
router.register(r'users', views.UserViewSet, basename='user')
router.register(r'roles', views.RoleViewSet, basename='role')
router.register(r'semesters', views.SemesterViewSet, basename='semester')
router.register(r'audit-logs', views.AuditLogViewSet, basename='auditlog')
router.register(r'notifications', views.NotificationViewSet, basename='notification')

# The API URLs are now determined automatically by the router
urlpatterns = [
    path('', include(router.urls)),

    # Additional API endpoints
    path('admin-dashboard/', views.DashboardStatsAPIView.as_view(), name='admin-dashboard'),
    path('exam-officer-dashboard/', views.ExamOfficerDashboardAPIView.as_view(), name='exam-officer-dashboard'),
    path('results-summary/', views.ResultsSummaryAPIView.as_view(), name='results-summary'),
    path('system-settings/', views.SystemSettingsAPIView.as_view(), name='system-settings'),
    path('security-events/', views.SecurityEventsAPIView.as_view(), name='security-events'),
    path('bulk-submit-scores/', views.bulk_submit_scores, name='bulk-submit-scores'),
    path('bulk-upload/students/', views.BulkStudentUploadAPIView.as_view(), name='bulk-upload-students'),
    path('bulk-upload/lecturers/', views.BulkLecturerUploadAPIView.as_view(), name='bulk-upload-lecturers'),
    path('register/', views.UserRegistrationAPIView.as_view(), name='user-registration'),
    path('student/gpa/', views.get_student_gpa, name='student-gpa'),
    path('student/cgpa-breakdown/', views.get_student_cgpa_breakdown, name='student-cgpa-breakdown'),
    path('exam-officer/students/', views.ExamOfficerStudentListAPIView.as_view(), name='exam-officer-students'),
    path('exam-officer/transcripts/<int:student_id>/', views.ExamOfficerTranscriptAPIView.as_view(), name='exam-officer-transcript'),
    path('exam-officer/records/<int:student_id>/', views.ExamOfficerRecordsAPIView.as_view(), name='exam-officer-records'),
    path('exam-officer/graduation-eligibility/<int:student_id>/', views.ExamOfficerGraduationEligibilityAPIView.as_view(), name='exam-officer-graduation-eligibility'),
    path('exam-officer/reports/<str:report_type>/', views.ExamOfficerReportsAPIView.as_view(), name='exam-officer-reports'),
    path('dean/dashboard/', views.DeanDashboardAPIView.as_view(), name='dean-dashboard'),
    path('dean/faculty-management/', views.DeanFacultyManagementAPIView.as_view(), name='dean-faculty-management'),
    path('dean/academic-oversight/', views.DeanAcademicOversightAPIView.as_view(), name='dean-academic-oversight'),
    path('dean/student-performance/', views.DeanStudentPerformanceAPIView.as_view(), name='dean-student-performance'),
    path('dean/reports/<str:report_type>/', views.DeanReportsAPIView.as_view(), name='dean-reports'),
    path('dean/approvals/', views.DeanApprovalsAPIView.as_view(), name='dean-approvals'),
    path('dean/approvals/approve/<int:result_id>/', views.dean_approve_result, name='dean-approve-result'),
    path('dean/approvals/reject/<int:result_id>/', views.dean_reject_result, name='dean-reject-result'),
]