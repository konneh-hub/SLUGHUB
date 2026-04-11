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
    path('token/', views.UserLoginAPIView.as_view(), name='token-obtain'),
    path('token/refresh/', views.TokenRefreshAPIView.as_view(), name='token-refresh'),
    path('password-reset/', views.PasswordResetAPIView.as_view(), name='password-reset'),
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
    path('hod/dashboard/', views.HODDashboardAPIView.as_view(), name='hod-dashboard'),
    path('hod/courses/', views.HODCourseManagementAPIView.as_view(), name='hod-courses'),
    path('hod/courses/<int:course_id>/', views.HODCourseManagementAPIView.as_view(), name='hod-course-detail'),
    path('hod/lecturers/', views.HODLecturerManagementAPIView.as_view(), name='hod-lecturers'),
    path('hod/students/', views.HODStudentManagementAPIView.as_view(), name='hod-students'),
    path('hod/results-review/', views.HODResultsReviewAPIView.as_view(), name='hod-results-review'),
    path('hod/timetable/', views.HODTimetableManagementAPIView.as_view(), name='hod-timetable'),
    path('hod/reports/<str:report_type>/', views.HODReportsAPIView.as_view(), name='hod-reports'),
    path('lecturer/dashboard/', views.LecturerDashboardAPIView.as_view(), name='lecturer-dashboard'),
    path('lecturer/courses/', views.LecturerCoursesAPIView.as_view(), name='lecturer-courses'),
    path('lecturer/class-management/', views.LecturerClassManagementAPIView.as_view(), name='lecturer-class-management'),
    path('lecturer/class-management/<int:course_id>/', views.LecturerClassManagementAPIView.as_view(), name='lecturer-class-management-detail'),
    path('lecturer/assessments/<int:course_id>/', views.LecturerAssessmentsAPIView.as_view(), name='lecturer-assessments'),
    path('lecturer/exam-scores/<int:course_id>/', views.LecturerExamScoresAPIView.as_view(), name='lecturer-exam-scores'),
    path('lecturer/results-summary/<int:course_id>/', views.LecturerResultsSummaryAPIView.as_view(), name='lecturer-results-summary'),
    path('lecturer/communication/', views.LecturerCommunicationAPIView.as_view(), name='lecturer-communication'),
    path('student/dashboard/', views.StudentDashboardAPIView.as_view(), name='student-dashboard'),
    path('student/available-courses/', views.StudentAvailableCoursesAPIView.as_view(), name='student-available-courses'),
    path('student/registered-courses/', views.StudentRegisteredCoursesAPIView.as_view(), name='student-registered-courses'),
    path('student/register-course/', views.student_register_course, name='student-register-course'),
    path('student/drop-course/<int:registration_id>/', views.student_drop_course, name='student-drop-course'),
    path('student/my-courses/', views.StudentMyCoursesAPIView.as_view(), name='student-my-courses'),
    path('student/semester-results/', views.StudentSemesterResultsAPIView.as_view(), name='student-semester-results'),
    path('student/transcript/', views.StudentTranscriptAPIView.as_view(), name='student-transcript'),
    path('student/attendance/', views.StudentAttendanceAPIView.as_view(), name='student-attendance'),
    path('student/profile/', views.StudentProfileAPIView.as_view(), name='student-profile'),
    path('student/upload-document/', views.student_upload_document, name='student-upload-document'),
    path('student/announcements/', views.StudentAnnouncementsAPIView.as_view(), name='student-announcements'),
    path('student/messages/', views.StudentMessagesAPIView.as_view(), name='student-messages'),
    path('student/send-message/', views.student_send_message, name='student-send-message'),
]