"""
API Tests for SLUGHUB Grading System

This module contains tests for the API endpoints to ensure role-based access control
and functionality work correctly.
"""

import csv
import io
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from accounts.models import StudentProfile, Role, StaffProfile
from results.models import CourseResult
from academics.models import Course, Semester, AcademicSession
from institutions.models import University, Faculty, Department

User = get_user_model()


class APITestBase(APITestCase):
    """Base class for API tests with common setup"""

    def setUp(self):
        # Create test university, faculty, department
        self.university = University.objects.create(
            name="Test University",
            code="TU"
        )
        self.faculty = Faculty.objects.create(
            name="Test Faculty",
            code="TF",
            university=self.university
        )
        self.department = Department.objects.create(
            name="Test Department",
            code="TD",
            faculty=self.faculty
        )

        # Create academic session
        self.academic_session = AcademicSession.objects.create(
            name="2024-2025",
            start_date="2024-09-01",
            end_date="2025-08-31"
        )

        # Create semester
        self.semester = Semester.objects.create(
            name="First Semester 2024/2025",
            session=self.academic_session,
            semester_type='fall',
            start_date="2024-09-01",
            end_date="2024-12-20"
        )

        # Create course
        self.course = Course.objects.create(
            code="TC101",
            title="Test Course",
            department=self.department,
            credit_units=3,
            level=100
        )

        # Create users with different roles
        self.student_user = User.objects.create_user(
            username='student',
            email='student@test.com',
            password='testpass123'
        )
        self.student_user.roles.create(name='student')

        self.lecturer_user = User.objects.create_user(
            username='lecturer',
            email='lecturer@test.com',
            password='testpass123'
        )
        self.lecturer_user.roles.create(name='lecturer')

        self.hod_user = User.objects.create_user(
            username='hod',
            email='hod@test.com',
            password='testpass123'
        )
        self.hod_user.roles.create(name='hod')
        self.hod_user.hod_department = self.department
        self.hod_user.save()

        self.dean_user = User.objects.create_user(
            username='dean',
            email='dean@test.com',
            password='testpass123'
        )
        self.dean_user.roles.create(name='dean')
        self.dean_user.dean_faculty = self.faculty
        self.dean_user.save()

        self.exam_officer_user = User.objects.create_user(
            username='exam_officer',
            email='exam_officer@test.com',
            password='testpass123'
        )
        self.exam_officer_user.roles.create(name='exam_officer')

        # Create student profile
        self.student_profile = StudentProfile.objects.create(
            user=self.student_user,
            matric_number="TU/2020/001",
            level="100",
            program="Computer Science"
        )

        # Create course result
        self.course_result = CourseResult.objects.create(
            student=self.student_user,
            course=self.course,
            semester=self.semester,
            ca_score=25,
            exam_score=65,
            status='draft',
            entered_by=self.lecturer_user
        )

        # Assign lecturer to course
        self.lecturer_user.course_allocations.create(course=self.course, semester=self.semester)


class CourseResultAPITest(APITestBase):
    """Test CourseResult API endpoints"""

    def test_student_can_view_own_results(self):
        """Test that students can only view their own results"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('courseresult-list')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should only return the student's own result
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['student_name'], self.student_user.username)

    def test_lecturer_can_view_assigned_course_results(self):
        """Test that lecturers can view results for courses they teach"""
        self.client.force_authenticate(user=self.lecturer_user)
        url = reverse('courseresult-list')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should return results for assigned courses
        self.assertEqual(len(response.data), 1)

    def test_lecturer_can_submit_scores(self):
        """Test that lecturers can submit scores for their courses"""
        self.client.force_authenticate(user=self.lecturer_user)
        url = reverse('courseresult-submit-scores', kwargs={'pk': self.course_result.id})

        data = {
            'ca_score': 28,
            'exam_score': 70
        }

        response = self.client.post(url, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.course_result.refresh_from_db()
        self.assertEqual(self.course_result.ca_score, 28)
        self.assertEqual(self.course_result.exam_score, 70)

    def test_hod_can_submit_for_review(self):
        """Test that HOD can submit results for review"""
        # First calculate grades
        self.course_result.save()

        self.client.force_authenticate(user=self.hod_user)
        url = reverse('courseresult-submit-for-review', kwargs={'pk': self.course_result.id})

        response = self.client.post(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.course_result.refresh_from_db()
        self.assertEqual(self.course_result.status, 'submitted')

    def test_workflow_progression(self):
        """Test the complete workflow: draft -> submitted -> dean_approved -> approved -> published"""
        # Start with draft
        self.assertEqual(self.course_result.status, 'draft')

        # Lecturer submits scores
        self.client.force_authenticate(user=self.lecturer_user)
        url = reverse('courseresult-submit-scores', kwargs={'pk': self.course_result.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # HOD submits for review
        self.client.force_authenticate(user=self.hod_user)
        url = reverse('courseresult-submit-for-review', kwargs={'pk': self.course_result.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.course_result.refresh_from_db()
        self.assertEqual(self.course_result.status, 'submitted')

        # Dean approves
        self.client.force_authenticate(user=self.dean_user)
        url = reverse('courseresult-dean-approve', kwargs={'pk': self.course_result.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.course_result.refresh_from_db()
        self.assertEqual(self.course_result.status, 'dean_approved')

        # Exam officer approves
        self.client.force_authenticate(user=self.exam_officer_user)
        url = reverse('courseresult-approve', kwargs={'pk': self.course_result.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.course_result.refresh_from_db()
        self.assertEqual(self.course_result.status, 'approved')

        # Exam officer publishes
        url = reverse('courseresult-publish', kwargs={'pk': self.course_result.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.course_result.refresh_from_db()
        self.assertEqual(self.course_result.status, 'published')


class UniversityAdminUserCreationAPITest(APITestBase):
    """Test user creation rights for university admins"""

    def setUp(self):
        super().setUp()
        self.university_admin = User.objects.create_user(
            username='university_admin',
            email='university_admin@test.com',
            password='testpass123'
        )
        self.university_admin.roles.create(name='university_admin')
        self.university_admin.university = self.university
        self.university_admin.save()
        self.client.force_authenticate(user=self.university_admin)

    def test_university_admin_can_create_exam_officer_within_university(self):
        url = reverse('user-list')
        response = self.client.post(url, {
            'username': 'exam_officer_1',
            'email': 'exam1@test.com',
            'first_name': 'Exam',
            'last_name': 'Officer',
            'roles': ['exam_officer'],
            'university': self.university.id,
            'is_active': True
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('temporary_password', response.data)
        created = User.objects.get(username='exam_officer_1')
        self.assertEqual(created.university, self.university)
        self.assertTrue(created.is_active)

    def test_university_admin_can_create_user_with_password(self):
        url = reverse('user-list')
        password = 'SecurePass123'
        response = self.client.post(url, {
            'username': 'exam_officer_pwd',
            'email': 'exam_pwd@test.com',
            'first_name': 'Exam',
            'last_name': 'Officer',
            'roles': ['exam_officer'],
            'university': self.university.id,
            'password': password,
            'is_active': True
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = User.objects.get(username='exam_officer_pwd')
        self.assertTrue(created.check_password(password))
        self.assertIsNone(response.data.get('temporary_password'))

    def test_university_admin_can_create_dean_with_faculty(self):
        url = reverse('user-list')
        response = self.client.post(url, {
            'username': 'dean_1',
            'email': 'dean1@test.com',
            'first_name': 'Dean',
            'last_name': 'Admin',
            'roles': ['dean'],
            'university': self.university.id,
            'faculty': self.faculty.id,
            'is_active': True
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = User.objects.get(username='dean_1')
        self.assertEqual(created.dean_faculty, self.faculty)
        self.assertEqual(created.university, self.university)

    def test_university_admin_can_create_hod_with_department(self):
        url = reverse('user-list')
        response = self.client.post(url, {
            'username': 'hod_1',
            'email': 'hod1@test.com',
            'first_name': 'HOD',
            'last_name': 'Admin',
            'roles': ['hod'],
            'university': self.university.id,
            'department': self.department.id,
            'is_active': True
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = User.objects.get(username='hod_1')
        self.assertEqual(created.hod_department, self.department)
        self.assertEqual(created.university, self.university)

    def test_university_admin_cannot_create_staff_outside_their_university(self):
        other_university = University.objects.create(name='Other University', code='OU')
        other_faculty = Faculty.objects.create(name='Other Faculty', code='OF', university=other_university)

        url = reverse('user-list')
        response = self.client.post(url, {
            'username': 'exam_officer_2',
            'email': 'exam2@test.com',
            'first_name': 'Exam',
            'last_name': 'Officer',
            'roles': ['exam_officer'],
            'university': other_university.id,
            'is_active': True
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('university', response.data)

    def test_university_admin_cannot_create_non_staff_role(self):
        url = reverse('user-list')
        response = self.client.post(url, {
            'username': 'student_1',
            'email': 'student1@test.com',
            'first_name': 'Student',
            'last_name': 'Admin',
            'roles': ['student'],
            'university': self.university.id,
            'is_active': True
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('roles', response.data)


class StudentGPAAPITest(APITestBase):
    """Test student GPA API endpoints"""

    def test_student_can_get_gpa(self):
        """Test that students can get their GPA information"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('student-gpa')

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('cgpa', response.data)
        self.assertIn('classification', response.data)

    def test_student_can_get_cgpa_breakdown(self):
        """Test that students can get detailed CGPA breakdown"""
        self.client.force_authenticate(user=self.student_user)
        url = reverse('student-cgpa-breakdown')

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should contain semester breakdown and overall CGPA


class BulkScoreSubmissionTest(APITestBase):
    """Test bulk score submission functionality"""

    def test_bulk_submit_scores(self):
        """Test bulk score submission for lecturers"""
        self.client.force_authenticate(user=self.lecturer_user)
        url = reverse('bulk-submit-scores')

        data = [{
            'course_result_id': self.course_result.id,
            'ca_score': 30,
            'exam_score': 75
        }]

        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)

        # Check that scores were updated
        self.course_result.refresh_from_db()
        self.assertEqual(self.course_result.ca_score, 30)
        self.assertEqual(self.course_result.exam_score, 75)


class BulkUserUploadTest(APITestBase):
    """Test bulk upload of student and lecturer pre-registrations"""

    def setUp(self):
        super().setUp()
        self.university_admin = User.objects.create_user(
            username='university_admin',
            email='university_admin@test.com',
            password='testpass123'
        )
        self.university_admin.roles.create(name='university_admin')
        self.university_admin.university = self.university
        self.university_admin.save()
        self.client.force_authenticate(user=self.university_admin)

    def test_bulk_upload_students_csv(self):
        url = reverse('bulk-upload-students')
        csv_data = (
            'Full Name,Student ID Number,Email,Program,Department\n'
            'Jane Doe,STD100,jane.doe@test.com,Computer Science,Computer Science\n'
        )
        uploaded_file = SimpleUploadedFile('students.csv', csv_data.encode('utf-8'), content_type='text/csv')

        response = self.client.post(url, {'file': uploaded_file}, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['created'], 1)
        created = User.objects.get(username='STD100')
        self.assertFalse(created.is_active)
        self.assertFalse(created.is_registered)
        self.assertEqual(created.university, self.university)

    def test_bulk_upload_lecturers_csv(self):
        url = reverse('bulk-upload-lecturers')
        csv_data = (
            'Full Name,Staff ID,Email,Department\n'
            'John Smith,STF100,john.smith@test.com,Computer Science\n'
        )
        uploaded_file = SimpleUploadedFile('lecturers.csv', csv_data.encode('utf-8'), content_type='text/csv')

        response = self.client.post(url, {'file': uploaded_file}, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['created'], 1)
        created = User.objects.get(username='STF100')
        self.assertFalse(created.is_active)
        self.assertFalse(created.is_registered)
        self.assertEqual(created.university, self.university)


class UserRegistrationTest(APITestBase):
    """Test self-registration for pre-uploaded users"""

    def test_successful_student_registration(self):
        # First, create a pre-uploaded student user
        student_role, _ = Role.objects.get_or_create(name='student')
        user = User.objects.create_user(
            username='STD100',
            email='student@test.com',
            first_name='Jane',
            last_name='Doe',
            password='temp123',
            is_active=False,
            is_registered=False,
            university=self.university
        )
        user.roles.add(student_role)
        StudentProfile.objects.create(
            user=user,
            matric_number='STD100',
            program='Computer Science',
            level='100',
            enrollment_date=None
        )

        url = reverse('user-registration')
        data = {
            'email': 'student@test.com',
            'id_number': 'STD100',
            'password': 'newpassword123',
            'first_name': 'Jane',
            'last_name': 'Doe'
        }

        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user.refresh_from_db()
        self.assertTrue(user.is_registered)
        self.assertTrue(user.is_active)
        self.assertTrue(user.check_password('newpassword123'))
        self.assertEqual(user.first_name, 'Jane')
        self.assertEqual(user.last_name, 'Doe')

    def test_successful_lecturer_registration(self):
        # Create a pre-uploaded lecturer user
        lecturer_role, _ = Role.objects.get_or_create(name='lecturer')
        user = User.objects.create_user(
            username='LEC100',
            email='lecturer@test.com',
            first_name='Dr. John',
            last_name='Smith',
            password='temp123',
            is_active=False,
            is_registered=False,
            university=self.university
        )
        user.roles.add(lecturer_role)
        StaffProfile.objects.create(
            user=user,
            employee_id='LEC100',
            department='Computer Science',
            position='Lecturer'
        )

        url = reverse('user-registration')
        data = {
            'email': 'lecturer@test.com',
            'id_number': 'LEC100',
            'password': 'newpassword123'
        }

        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user.refresh_from_db()
        self.assertTrue(user.is_registered)
        self.assertTrue(user.is_active)
        self.assertTrue(user.check_password('newpassword123'))

    def test_registration_with_wrong_email(self):
        url = reverse('user-registration')
        data = {
            'email': 'nonexistent@test.com',
            'id_number': 'STD100',
            'password': 'password123'
        }

        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('No unregistered account found', str(response.data))

    def test_registration_with_wrong_id(self):
        # Create a user with different ID
        student_role, _ = Role.objects.get_or_create(name='student')
        user = User.objects.create_user(
            username='STD100',
            email='student@test.com',
            password='temp123',
            is_active=False,
            is_registered=False,
            university=self.university
        )
        user.roles.add(student_role)
        StudentProfile.objects.create(
            user=user,
            matric_number='STD200',  # Different ID
            program='Computer Science'
        )

        url = reverse('user-registration')
        data = {
            'email': 'student@test.com',
            'id_number': 'STD100',  # Wrong ID
            'password': 'password123'
        }

        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('does not match', str(response.data))

    def test_registration_already_registered_user(self):
        # Create an already registered user
        student_role, _ = Role.objects.get_or_create(name='student')
        user = User.objects.create_user(
            username='STD100',
            email='student@test.com',
            password='temp123',
            is_active=True,
            is_registered=True,  # Already registered
            university=self.university
        )
        user.roles.add(student_role)
        StudentProfile.objects.create(
            user=user,
            matric_number='STD100',
            program='Computer Science'
        )

        url = reverse('user-registration')
        data = {
            'email': 'student@test.com',
            'id_number': 'STD100',
            'password': 'password123'
        }

        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('No unregistered account found', str(response.data))
