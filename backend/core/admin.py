from django.contrib import admin
from django.contrib.admin import AdminSite
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.template.response import TemplateResponse
from django.urls import path
from django.utils.translation import gettext_lazy as _
from django.db import models

from accounts.models import User, Role, StudentProfile, StaffProfile
from institutions.models import University, Faculty, Department, Program, UniversityGradingConfig
from academics.models import Course, Semester, CourseAllocation, Attendance
from results.models import CourseResult, SemesterResult
from core.models import AuditLog, Notification


class SystemAdminSite(AdminSite):
    site_header = "SLUGHUB System Administration"
    site_title = "SLUGHUB Admin"
    index_title = "Global Dashboard"
    login_template = 'admin/login.html'

    def has_permission(self, request):
        user = request.user
        if not user.is_active or not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        return getattr(user, 'roles', None) and user.roles.filter(name='system_admin').exists()

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('', self.admin_view(self.global_dashboard), name='index'),
            path('universities/', self.admin_view(self.universities_page), name='universities'),
            path('users/', self.admin_view(self.users_page), name='users'),
            path('roles/', self.admin_view(self.roles_page), name='roles'),
            path('academic-settings/', self.admin_view(self.academic_settings_page), name='academic_settings'),
            path('results/', self.admin_view(self.results_page), name='results'),
            path('audit-logs/', self.admin_view(self.audit_logs_page), name='audit_logs'),
            path('settings/', self.admin_view(self.settings_page), name='settings'),
            path('security/', self.admin_view(self.security_page), name='security'),
        ]
        return custom_urls + urls[1:]

    def global_dashboard(self, request, extra_context=None):
        extra_context = extra_context or {}
        total_universities = University.objects.count()
        total_users = User.objects.count()
        active_students = User.objects.filter(roles__name='student', is_active=True).count()
        total_roles = Role.objects.count()
        total_courses = Course.objects.count()
        total_departments = Department.objects.count()
        total_audit_events = AuditLog.objects.count()
        recent_activity = AuditLog.objects.order_by('-timestamp')[:15]
        recent_notifications = Notification.objects.order_by('-created_date')[:5]

        extra_context.update({
            'dashboard_stats': {
                'total_universities': total_universities,
                'total_users': total_users,
                'active_students': active_students,
                'total_roles': total_roles,
                'total_courses': total_courses,
                'total_departments': total_departments,
                'total_audit_events': total_audit_events,
                'health_status': '✓ All Systems',
            },
            'recent_activity': recent_activity,
            'recent_notifications': recent_notifications,
        })

        return TemplateResponse(request, 'admin/dashboard_home.html', extra_context)

    def universities_page(self, request, extra_context=None):
        extra_context = extra_context or {}
        universities = University.objects.all()
        extra_context.update({'universities': universities})
        return TemplateResponse(request, 'admin/universities_management.html', extra_context)

    def users_page(self, request, extra_context=None):
        extra_context = extra_context or {}
        users = User.objects.all().prefetch_related('roles', 'university')
        extra_context.update({'users': users})
        return TemplateResponse(request, 'admin/users_management.html', extra_context)

    def roles_page(self, request, extra_context=None):
        extra_context = extra_context or {}
        roles = Role.objects.all()
        extra_context.update({'roles': roles})
        return TemplateResponse(request, 'admin/roles_management.html', extra_context)

    def academic_settings_page(self, request, extra_context=None):
        extra_context = extra_context or {}
        semesters = Semester.objects.all()
        extra_context.update({'semesters': semesters})
        return TemplateResponse(request, 'admin/academic_settings.html', extra_context)

    def results_page(self, request, extra_context=None):
        extra_context = extra_context or {}
        grading_configs = UniversityGradingConfig.objects.all()
        total_results = CourseResult.objects.count()
        published_results = CourseResult.objects.filter(status='published').count()
        pending_results = CourseResult.objects.filter(status='pending').count()
        avg_gpa = SemesterResult.objects.values('gpa').aggregate(avg=models.Avg('gpa'))['avg'] or 0.0

        extra_context.update({
            'grading_configs': grading_configs,
            'results_stats': {
                'total_results': total_results,
                'published': published_results,
                'pending': pending_results,
                'average_gpa': avg_gpa,
            }
        })
        return TemplateResponse(request, 'admin/results_grading.html', extra_context)

    def audit_logs_page(self, request, extra_context=None):
        extra_context = extra_context or {}
        audit_logs = AuditLog.objects.order_by('-timestamp')[:50]
        extra_context.update({'audit_logs': audit_logs})
        return TemplateResponse(request, 'admin/audit_logs.html', extra_context)

    def settings_page(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context.update({
            'system_settings': {
                'name': 'SLUGHub',
                'last_backup': None,
                'backup_size': 'N/A'
            }
        })
        return TemplateResponse(request, 'admin/system_settings.html', extra_context)

    def security_page(self, request, extra_context=None):
        extra_context = extra_context or {}
        security_events = AuditLog.objects.filter(action='login').order_by('-timestamp')[:20]
        extra_context.update({'security_events': security_events})
        return TemplateResponse(request, 'admin/security.html', extra_context)

    def get_admin_url(self, name):
        try:
            return self.reverse(name)
        except Exception:
            return '#'


system_admin_site = SystemAdminSite(name='system_admin')


class RoleAdmin(admin.ModelAdmin):
    list_display = ('name',)


class UserAdmin(DjangoUserAdmin):
    list_display = ('username', 'email', 'university', 'is_active', 'is_system_admin')
    list_filter = ('is_active', 'roles', 'university')
    filter_horizontal = ('roles',)
    fieldsets = DjangoUserAdmin.fieldsets + (
        (_('Additional Info'), {'fields': ('university', 'roles')}),
    )
    actions = ['activate_accounts', 'suspend_accounts']

    def is_system_admin(self, obj):
        return obj.roles.filter(name='system_admin').exists() or obj.is_superuser
    is_system_admin.boolean = True
    is_system_admin.short_description = 'System Admin'

    def activate_accounts(self, request, queryset):
        queryset.update(is_active=True)
    activate_accounts.short_description = 'Activate selected accounts'

    def suspend_accounts(self, request, queryset):
        queryset.update(is_active=False)
    suspend_accounts.short_description = 'Suspend selected accounts'


class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'matric_number', 'level', 'program', 'cgpa', 'classification')
    search_fields = ('user__username', 'matric_number')


class StaffProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'department', 'position', 'employee_id')
    search_fields = ('user__username', 'employee_id')


class UniversityAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'website', 'established_year')
    search_fields = ('name', 'code')


class FacultyAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'university', 'dean')
    search_fields = ('name', 'code', 'university__name')


class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'faculty', 'hod')
    search_fields = ('name', 'code', 'faculty__name')


class UniversityGradingConfigAdmin(admin.ModelAdmin):
    list_display = ('university', 'is_active', 'ca_weight', 'exam_weight', 'ca_max_score', 'exam_max_score')
    search_fields = ('university__name',)


class CourseAdmin(admin.ModelAdmin):
    list_display = ('code', 'title', 'department', 'credit_units', 'level')
    search_fields = ('code', 'title')


class SemesterAdmin(admin.ModelAdmin):
    list_display = ('name', 'session', 'semester_type', 'start_date', 'end_date')
    search_fields = ('name',)


class CourseAllocationAdmin(admin.ModelAdmin):
    list_display = ('course', 'lecturer', 'semester', 'allocated_date')
    search_fields = ('course__code', 'lecturer__username')


class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'semester', 'date', 'status')
    search_fields = ('student__username', 'course__code')


class CourseResultAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'semester', 'status', 'grade', 'grade_point', 'entered_by')
    list_filter = ('status', 'grade')
    search_fields = ('student__username', 'course__code')


class SemesterResultAdmin(admin.ModelAdmin):
    list_display = ('student', 'semester', 'gpa', 'total_credits', 'calculated_date')
    search_fields = ('student__username', 'semester__name')


class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'model_name', 'object_repr', 'timestamp')
    list_filter = ('action', 'model_name')
    search_fields = ('user__username', 'object_repr', 'changes')


class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'notification_type', 'is_read', 'created_date')
    list_filter = ('notification_type', 'is_read')
    search_fields = ('user__username', 'title')


system_admin_site.register(User, UserAdmin)
system_admin_site.register(Role, RoleAdmin)
system_admin_site.register(StudentProfile, StudentProfileAdmin)
system_admin_site.register(StaffProfile, StaffProfileAdmin)
system_admin_site.register(University, UniversityAdmin)
system_admin_site.register(Faculty, FacultyAdmin)
system_admin_site.register(Department, DepartmentAdmin)
system_admin_site.register(Program)
system_admin_site.register(UniversityGradingConfig, UniversityGradingConfigAdmin)
system_admin_site.register(Course, CourseAdmin)
system_admin_site.register(Semester, SemesterAdmin)
system_admin_site.register(CourseAllocation, CourseAllocationAdmin)
system_admin_site.register(Attendance, AttendanceAdmin)
system_admin_site.register(CourseResult, CourseResultAdmin)
system_admin_site.register(SemesterResult, SemesterResultAdmin)
system_admin_site.register(AuditLog, AuditLogAdmin)
system_admin_site.register(Notification, NotificationAdmin)
