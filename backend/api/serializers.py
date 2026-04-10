"""
API Serializers for SLUGHUB Grading System
"""

import decimal
from rest_framework import serializers
from django.contrib.auth import get_user_model
from results.models import CourseResult, SemesterResult
from accounts.models import StudentProfile, Role
from academics.models import Course, Semester
from institutions.models import University, UniversityGradingConfig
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
    matric_number = serializers.CharField(read_only=True)
    cgpa_info = serializers.SerializerMethodField()

    class Meta:
        model = StudentProfile
        fields = [
            'id', 'user_name', 'matric_number', 'level', 'program',
            'cgpa', 'classification', 'cgpa_info'
        ]
        read_only_fields = ['id', 'cgpa', 'classification']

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
    full_name = serializers.CharField(source='get_full_name', read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'full_name', 'university', 'roles', 'is_active']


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
    password = serializers.CharField(write_only=True, required=False, default='TempPass123!')

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'password', 'roles', 'university']
        extra_kwargs = {
            'password': {'write_only': True, 'required': False}
        }

    def create(self, validated_data):
        roles = validated_data.pop('roles', [])
        password = validated_data.pop('password', 'TempPass123!')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        user.roles.set(roles)
        return user

    def update(self, instance, validated_data):
        roles = validated_data.pop('roles', None)
        password = validated_data.pop('password', None)
        for key, value in validated_data.items():
            setattr(instance, key, value)
        if password:
            instance.set_password(password)
        instance.save()
        if roles is not None:
            instance.roles.set(roles)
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