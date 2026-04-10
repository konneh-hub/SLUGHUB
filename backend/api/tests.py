"""
API Tests for SLUGHUB Grading System

This module contains tests for the API endpoints to ensure role-based access control
and functionality work correctly.
"""

import json
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from accounts.models import StudentProfile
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
