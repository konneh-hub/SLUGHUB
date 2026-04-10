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
    path('results-summary/', views.ResultsSummaryAPIView.as_view(), name='results-summary'),
    path('system-settings/', views.SystemSettingsAPIView.as_view(), name='system-settings'),
    path('security-events/', views.SecurityEventsAPIView.as_view(), name='security-events'),
    path('bulk-submit-scores/', views.bulk_submit_scores, name='bulk-submit-scores'),
    path('student/gpa/', views.get_student_gpa, name='student-gpa'),
    path('student/cgpa-breakdown/', views.get_student_cgpa_breakdown, name='student-cgpa-breakdown'),
]