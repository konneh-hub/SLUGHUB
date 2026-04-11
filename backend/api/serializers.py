"""
API Serializers for SLUGHUB Grading System
"""

import decimal
import secrets
from rest_framework import serializers
from django.contrib.auth import get_user_model
from results.models import CourseResult, SemesterResult
from accounts.models import StudentProfile, StaffProfile, Role
from academics.models import AcademicSession, Course, Semester
from institutions.models import Department, Faculty, Program, University, UniversityGradingConfig
from registration.models import CourseRegistration
from core.models import AuditLog, Notification

User = get_user_model()


class NullableDecimalField(serializers.DecimalField):
    """DecimalField that properly handles None values"""
    
    def to_representation(self, value):
        if value is None:
            return None
        try:
            return super().to_representation(value)
        except decimal.InvalidOperation:
            return None
    
    def quantize(self, value):
        if value is None:
            return None
        return super().quantize(value)


class CourseResultSerializer(serializers.ModelSerializer):
    """Serializer for CourseResult with role-based field access"""
    course_code = serializers.CharField(source='course.code', read_only=True)
    course_title = serializers.CharField(source='course.title', read_only=True)
    student_name = serializers.CharField(source='student.username', read_only=True)
    semester_name = serializers.CharField(source='semester.name', read_only=True)
    credit_units = serializers.IntegerField(source='course.credit_units', read_only=True)
    ca_score = NullableDecimalField(max_digits=5, decimal_places=2)
    exam_score = NullableDecimalField(max_digits=5, decimal_places=2)
    total_score = NullableDecimalField(max_digits=5, decimal_places=2, read_only=True)
    weighted_score = NullableDecimalField(max_digits=5, decimal_places=2, read_only=True)
    grade_point = NullableDecimalField(max_digits=3, decimal_places=1, read_only=True)

    class Meta:
        model = CourseResult
        fields = [
            'id', 'course_code', 'course_title', 'student_name', 'semester_name',
            'ca_score', 'exam_score', 'total_score', 'weighted_score',
            'grade', 'grade_point', 'credit_units', 'status',
            'entered_date', 'submitted_date', 'dean_approved_date', 'approved_date', 'published_date'
        ]
        read_only_fields = ['id', 'total_score', 'weighted_score', 'grade', 'grade_point',
                          'entered_date', 'submitted_date', 'dean_approved_date',
                          'approved_date', 'published_date']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        if request and request.user:
            user_roles = request.user.roles.values_list('name', flat=True)

            # Lecturers can only edit scores in draft status
            if 'lecturer' in user_roles and self.instance is not None and hasattr(self.instance, 'status'):
                if self.instance.status != 'draft':
                    self.fields['ca_score'].read_only = True
                    self.fields['exam_score'].read_only = True

            # Students can only view their own results
            if 'student' in user_roles:
                self.fields['ca_score'].read_only = True
                self.fields['exam_score'].read_only = True
        
        # Replace the grade_point field with our custom nullable field
        self.fields['grade_point'] = NullableDecimalField(max_digits=3, decimal_places=1, read_only=True)


class CourseResultCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating CourseResult scores"""

    class Meta:
        model = CourseResult
        fields = ['ca_score', 'exam_score']

    def validate_ca_score(self, value):
        if value is not None and (value < 0 or value > 40):
            raise serializers.ValidationError("CA score must be between 0 and 40")
        return value

    def validate_exam_score(self, value):
        if value is not None and (value < 0 or value > 60):
            raise serializers.ValidationError("Exam score must be between 0 and 60")
        return value


class SemesterResultSerializer(serializers.ModelSerializer):
    """Serializer for SemesterResult"""
    semester_name = serializers.CharField(source='semester.name', read_only=True)
    student_name = serializers.CharField(source='student.username', read_only=True)

    class Meta:
        model = SemesterResult
        fields = ['id', 'semester_name', 'student_name', 'gpa', 'total_credits', 'calculated_date']
        read_only_fields = ['id', 'gpa', 'total_credits', 'calculated_date']


class StudentProfileSerializer(serializers.ModelSerializer):
    """Serializer for StudentProfile with CGPA and classification"""
    user_name = serializers.CharField(source='user.username', read_only=True)
    full_name = serializers.SerializerMethodField()
    program_name = serializers.CharField(source='program.name', read_only=True)
    matric_number = serializers.CharField(read_only=True)
    cgpa_info = serializers.SerializerMethodField()

    class Meta:
        model = StudentProfile
        fields = [
            'id', 'user_name', 'full_name', 'matric_number', 'level', 'program', 'program_name',
            'cgpa', 'classification', 'cgpa_info'
        ]
        read_only_fields = ['id', 'cgpa', 'classification']

    def get_full_name(self, obj):
        return f"{obj.user.first_name} {obj.user.last_name}".strip()

    def get_cgpa_info(self, obj):
        return obj.get_academic_standing()


class UniversityGradingConfigSerializer(serializers.ModelSerializer):
    """Serializer for UniversityGradingConfig"""

    class Meta:
        model = UniversityGradingConfig
        fields = [
            'id', 'university', 'grade_scale', 'ca_weight', 'exam_weight',
            'ca_max_score', 'exam_max_score', 'cgpa_classification_ranges',
            'is_active', 'created_date', 'updated_date'
        ]
        read_only_fields = ['id', 'created_date', 'updated_date']

    def validate(self, data):
        ca_weight = data.get('ca_weight', 0.30)
        exam_weight = data.get('exam_weight', 0.70)

        if ca_weight + exam_weight != 1.0:
            raise serializers.ValidationError(
                "CA weight + Exam weight must equal 1.0"
            )
        return data


class UniversitySerializer(serializers.ModelSerializer):
    class Meta:
        model = University
        fields = ['id', 'name', 'code', 'website', 'established_year', 'is_active']


class FacultySerializer(serializers.ModelSerializer):
    university = serializers.CharField(source='university.name', read_only=True)
    dean = serializers.CharField(source='dean.username', default=None, read_only=True)

    class Meta:
        model = Faculty
        fields = ['id', 'name', 'code', 'university', 'dean']


class DepartmentSerializer(serializers.ModelSerializer):
    faculty = serializers.CharField(source='faculty.name', read_only=True)
    hod = serializers.CharField(source='hod.username', default=None, read_only=True)

    class Meta:
        model = Department
        fields = ['id', 'name', 'code', 'faculty', 'hod']


class ProgramSerializer(serializers.ModelSerializer):
    department = serializers.CharField(source='department.name', read_only=True)
    department_code = serializers.CharField(source='department.code', read_only=True)

    class Meta:
        model = Program
        fields = ['id', 'name', 'code', 'department', 'department_code', 'duration', 'level']


class AcademicSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AcademicSession
        fields = ['id', 'name', 'start_date', 'end_date']


class CourseSerializer(serializers.ModelSerializer):
    department = serializers.CharField(source='department.name', read_only=True)
    faculty = serializers.CharField(source='department.faculty.name', read_only=True)
    university = serializers.CharField(source='department.faculty.university.name', read_only=True)

    class Meta:
        model = Course
        fields = ['id', 'code', 'title', 'department', 'faculty', 'university', 'credit_units', 'level']


class CourseRegistrationSerializer(serializers.ModelSerializer):
    student = serializers.CharField(source='student.username', read_only=True)
    course = serializers.CharField(source='course.code', read_only=True)
    course_title = serializers.CharField(source='course.title', read_only=True)
    semester = serializers.CharField(source='semester.name', read_only=True)
    approved_by = serializers.CharField(source='approved_by.username', default=None, read_only=True)

    class Meta:
        model = CourseRegistration
        fields = [
            'id', 'student', 'course', 'course_title', 'semester', 'status',
            'submitted_date', 'approved_date', 'approved_by', 'rejection_reason'
        ]
        read_only_fields = [
            'id', 'student', 'course', 'course_title', 'semester', 'status',
            'submitted_date', 'approved_date', 'approved_by'
        ]


class RoleSerializer(serializers.ModelSerializer):
    user_count = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = ['id', 'name', 'user_count']

    def get_user_count(self, obj):
        return obj.user_set.count()


class UserSerializer(serializers.ModelSerializer):
    roles = serializers.StringRelatedField(many=True)
    university = serializers.CharField(source='university.name', default='N/A', read_only=True)
    faculty = serializers.SerializerMethodField(read_only=True)
    department = serializers.SerializerMethodField(read_only=True)
    full_name = serializers.CharField(source='get_full_name', read_only=True)
    is_registered = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'full_name', 'university', 'faculty', 'department', 'roles', 'is_active', 'is_registered']

    def get_faculty(self, obj):
        return getattr(obj, 'dean_faculty', None).name if getattr(obj, 'dean_faculty', None) else None

    def get_department(self, obj):
        return getattr(obj, 'hod_department', None).name if getattr(obj, 'hod_department', None) else None


class UserCreateSerializer(serializers.ModelSerializer):
    roles = serializers.SlugRelatedField(
        many=True,
        slug_field='name',
        queryset=Role.objects.all()
    )
    university = serializers.PrimaryKeyRelatedField(
        queryset=University.objects.all(),
        allow_null=True,
        required=False
    )
    faculty = serializers.PrimaryKeyRelatedField(
        queryset=Faculty.objects.all(),
        allow_null=True,
        required=False
    )
    department = serializers.PrimaryKeyRelatedField(
        queryset=Department.objects.all(),
        allow_null=True,
        required=False
    )
    is_active = serializers.BooleanField(required=False, default=True)
    is_registered = serializers.BooleanField(required=False, default=True)
    password = serializers.CharField(write_only=True, required=False)
    temporary_password = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'password', 'temporary_password', 'roles', 'university',
            'faculty', 'department', 'is_active', 'is_registered'
        ]
        extra_kwargs = {
            'password': {'write_only': True, 'required': False}
        }

    def validate(self, data):
        roles = data.get('roles', [])
        role_names = {role.name if hasattr(role, 'name') else role for role in roles}
        university = data.get('university')
        faculty = data.get('faculty')
        department = data.get('department')
        request = self.context.get('request')

        if 'university_admin' in role_names and university is None:
            raise serializers.ValidationError({
                'university': 'University Admin accounts must be linked to a university.'
            })

        if request and request.user.has_role('university_admin'):
            allowed_roles = {'exam_officer', 'dean', 'hod'}
            if not role_names.intersection(allowed_roles):
                raise serializers.ValidationError({
                    'roles': 'University Admin can only create staff accounts for exam_officer, dean, or hod.'
                })
            if university is None or university != request.user.university:
                raise serializers.ValidationError({
                    'university': 'University Admin can only create users within their own university.'
                })

        if 'dean' in role_names:
            if faculty is None:
                raise serializers.ValidationError({
                    'faculty': 'Dean accounts must be assigned to a faculty.'
                })
            if university is not None and faculty.university != university:
                raise serializers.ValidationError({
                    'faculty': 'Selected faculty does not belong to the chosen university.'
                })

        if 'hod' in role_names:
            if department is None:
                raise serializers.ValidationError({
                    'department': 'HOD accounts must be assigned to a department.'
                })
            if university is not None and department.faculty.university != university:
                raise serializers.ValidationError({
                    'department': 'Selected department does not belong to the chosen university.'
                })

        if 'hod' not in role_names and department is not None:
            raise serializers.ValidationError({
                'department': 'Department may only be set for HOD accounts.'
            })

        if 'dean' not in role_names and faculty is not None:
            raise serializers.ValidationError({
                'faculty': 'Faculty may only be set for Dean accounts.'
            })

        return data

    def _assign_role_links(self, user, faculty, department):
        if faculty and user.roles.filter(name='dean').exists():
            if faculty.dean and faculty.dean != user:
                raise serializers.ValidationError({
                    'faculty': 'Selected faculty already has a dean assigned.'
                })
            faculty.dean = user
            faculty.save()

        if department and user.roles.filter(name='hod').exists():
            if department.hod and department.hod != user:
                raise serializers.ValidationError({
                    'department': 'Selected department already has a hod assigned.'
                })
            department.hod = user
            department.save()

    def create(self, validated_data):
        roles = validated_data.pop('roles', [])
        faculty = validated_data.pop('faculty', None)
        department = validated_data.pop('department', None)
        is_active = validated_data.pop('is_active', True)
        is_registered = validated_data.pop('is_registered', True)
        password = validated_data.pop('password', None)
        generated_password = False
        if not password:
            password = secrets.token_urlsafe(10)
            generated_password = True

        user = User(**validated_data)
        user.is_active = is_active
        user.is_registered = is_registered
        user.set_password(password)
        user.save()
        user.roles.set(roles)

        self._assign_role_links(user, faculty, department)

        if user.has_role('university_admin') and user.university is None:
            raise serializers.ValidationError('University Admin users must belong to a university.')

        self._temporary_password = password if generated_password else None
        return user

    def get_temporary_password(self, obj):
        return getattr(self, '_temporary_password', None)

    def update(self, instance, validated_data):
        roles = validated_data.pop('roles', None)
        faculty = validated_data.pop('faculty', None)
        department = validated_data.pop('department', None)
        password = validated_data.pop('password', None)
        is_registered = validated_data.pop('is_registered', None)

        for key, value in validated_data.items():
            setattr(instance, key, value)

        if is_registered is not None:
            instance.is_registered = is_registered

        if password:
            instance.set_password(password)

        if roles is not None:
            instance.roles.set(roles)

        instance.save()

        if faculty or department:
            self._assign_role_links(instance, faculty, department)

        return instance


class SemesterSerializer(serializers.ModelSerializer):
    session_name = serializers.CharField(source='session.name', read_only=True)

    class Meta:
        model = Semester
        fields = ['id', 'name', 'semester_type', 'session_name', 'start_date', 'end_date', 'is_active']


class AuditLogSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source='user.username', default='System')

    class Meta:
        model = AuditLog
        fields = ['id', 'user', 'action', 'model_name', 'object_repr', 'ip_address', 'timestamp']


class NotificationSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = Notification
        fields = ['id', 'user', 'title', 'notification_type', 'is_read', 'created_date']


class ScoreSubmissionSerializer(serializers.Serializer):
    """Serializer for score submission requests"""
    course_result_id = serializers.IntegerField()
    ca_score = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=100)
    exam_score = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=100)


class WorkflowActionSerializer(serializers.Serializer):
    """Serializer for workflow actions (submit, approve, publish)"""
    action = serializers.ChoiceField(choices=[
        ('submit', 'Submit for Review'),
        ('dean_approve', 'Dean Approve'),
        ('approve', 'Exam Officer Approve'),
        ('publish', 'Publish Results'),
    ])
    course_result_ids = serializers.ListField(
        child=serializers.IntegerField(),
        allow_empty=False
    )
    notes = serializers.CharField(required=False, allow_blank=True)

class UserRegistrationSerializer(serializers.Serializer):
    """Serializer for registering users and matching pre-uploaded accounts."""
    username = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField()
    id_number = serializers.CharField(max_length=20)
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(required=False, allow_blank=True)
    last_name = serializers.CharField(required=False, allow_blank=True)

    def validate(self, data):
        email = data['email']
        id_number = data['id_number']
        username = data.get('username') or email.split('@')[0]
        data['username'] = username

        user = User.objects.filter(email=email).first()
        if user and user.is_registered:
            raise serializers.ValidationError('An account with this email already exists.')

        if user is not None:
            data['user'] = user
            if user.has_role('student') or hasattr(user, 'studentprofile'):
                try:
                    profile = user.studentprofile
                    if profile.matric_number != id_number:
                        raise serializers.ValidationError('The provided ID does not match the account details.')
                except StudentProfile.DoesNotExist:
                    StudentProfile.objects.create(user=user, matric_number=id_number)
            elif user.has_role('lecturer') or user.has_role('hod') or user.has_role('dean') or user.has_role('exam_officer') or user.has_role('university_admin') or user.has_role('system_admin'):
                try:
                    profile = user.staffprofile
                    if profile.employee_id != id_number:
                        raise serializers.ValidationError('The provided ID does not match the account details.')
                except StaffProfile.DoesNotExist:
                    raise serializers.ValidationError('Account profile not found. Please contact your administrator.')
            else:
                student_role, _ = Role.objects.get_or_create(name='student')
                user.roles.add(student_role)
                StudentProfile.objects.get_or_create(user=user, defaults={'matric_number': id_number})
            return data

        if User.objects.filter(username=username).exists():
            base_username = username
            counter = 1
            while User.objects.filter(username=f'{base_username}{counter}').exists():
                counter += 1
            data['username'] = f'{base_username}{counter}'

        return data

    def save(self):
        user = self.validated_data.get('user')
        username = self.validated_data['username']
        password = self.validated_data['password']
        email = self.validated_data['email']
        first_name = self.validated_data.get('first_name')
        last_name = self.validated_data.get('last_name')
        id_number = self.validated_data['id_number']

        if user is None:
            user = User(
                username=username,
                email=email,
                first_name=first_name or '',
                last_name=last_name or '',
                is_active=True,
                is_registered=True,
            )
            user.set_password(password)
            user.save()
            student_role, _ = Role.objects.get_or_create(name='student')
            user.roles.add(student_role)
            StudentProfile.objects.create(user=user, matric_number=id_number)
            return user

        user.set_password(password)
        if first_name:
            user.first_name = first_name
        if last_name:
            user.last_name = last_name
        user.is_registered = True
        user.is_active = True
        user.save()
        return user


class PasswordResetSerializer(serializers.Serializer):
    email = serializers.EmailField()
    id_number = serializers.CharField(max_length=20)
    password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True, min_length=8)

    def validate(self, data):
        if data['password'] != data['confirm_password']:
            raise serializers.ValidationError('Passwords do not match.')

        try:
            user = User.objects.get(email=data['email'])
        except User.DoesNotExist:
            raise serializers.ValidationError('No account was found for the provided email address.')

        id_number = data['id_number']
        if user.has_role('student') or hasattr(user, 'studentprofile'):
            try:
                profile = user.studentprofile
                if profile.matric_number != id_number:
                    raise serializers.ValidationError('The provided ID does not match the account details.')
            except StudentProfile.DoesNotExist:
                raise serializers.ValidationError('The provided ID does not match the account details.')
        elif user.has_role('lecturer') or user.has_role('hod') or user.has_role('dean') or user.has_role('exam_officer') or user.has_role('university_admin') or user.has_role('system_admin'):
            try:
                profile = user.staffprofile
                if profile.employee_id != id_number:
                    raise serializers.ValidationError('The provided ID does not match the account details.')
            except StaffProfile.DoesNotExist:
                raise serializers.ValidationError('The provided ID does not match the account details.')
        else:
            raise serializers.ValidationError('The provided ID does not match the account details.')

        data['user'] = user
        return data

    def save(self):
        user = self.validated_data['user']
        user.set_password(self.validated_data['password'])
        user.is_registered = True
        user.is_active = True
        user.save()
        return user