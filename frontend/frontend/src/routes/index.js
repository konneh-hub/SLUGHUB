/**
 * Application Routes Configuration
 */

import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import ProtectedRoute from './ProtectedRoute';

// Pages
import LoginPage from '../pages/LoginPage';
import RegisterPage from '../pages/RegisterPage';
import DashboardPage from '../pages/DashboardPage';
import UnauthorizedPage from '../pages/UnauthorizedPage';

// Role-specific pages
import AdminDashboard from '../pages/admin/UniversityAdminDashboard';
import UsersPage from '../pages/admin/UsersPage';
import SettingsPage from '../pages/admin/SettingsPage';
import AcademicStructurePage from '../pages/admin/AcademicStructurePage';
import AcademicCalendarPage from '../pages/admin/AcademicCalendarPage';
import CurriculumPage from '../pages/admin/CurriculumPage';
import ReportsPage from '../pages/admin/ReportsPage';
import CommunicationPage from '../pages/admin/CommunicationPage';
import StudentDashboard from '../pages/student/StudentDashboard';
import ResultsPage from '../pages/student/ResultsPage';
import GpaPage from '../pages/student/GpaPage';
import LecturerDashboard from '../pages/lecturer/LecturerDashboard';
import ScoresPage from '../pages/lecturer/ScoresPage';
import HodReviewPage from '../pages/hod/HodReviewPage';
import ExamOfficerDashboard from '../pages/examOfficer/ExamOfficerApprovePage';
import ExamOfficerRegistrationApprovalsPage from '../pages/examOfficer/ExamOfficerRegistrationApprovalsPage';
import ExamOfficerRegistrationReportsPage from '../pages/examOfficer/ExamOfficerRegistrationReportsPage';
import ExamOfficerApproveResultsPage from '../pages/examOfficer/ExamOfficerApproveResultsPage';
import ExamOfficerPublishResultsPage from '../pages/examOfficer/ExamOfficerPublishResultsPage';
import ExamOfficerCompileResultsPage from '../pages/examOfficer/ExamOfficerCompileResultsPage';
import ExamOfficerModerateResultsPage from '../pages/examOfficer/ExamOfficerModerateResultsPage';
import ExamOfficerValidateResultsPage from '../pages/examOfficer/ExamOfficerValidateResultsPage';
import ExamOfficerResultsProcessingPage from '../pages/examOfficer/ExamOfficerResultsProcessingPage';
import ExamOfficerTranscriptsPage from '../pages/examOfficer/ExamOfficerTranscriptsPage';
import ExamOfficerGraduationPage from '../pages/examOfficer/ExamOfficerGraduationPage';
import ExamOfficerRecordsPage from '../pages/examOfficer/ExamOfficerRecordsPage';
import ExamOfficerReportsPage from '../pages/examOfficer/ExamOfficerReportsPage';

// Dean pages
import DeanDashboardPage from '../pages/dean/DeanDashboardPage';
import DeanFacultyManagementPage from '../pages/dean/DeanFacultyManagementPage';
import DeanAcademicOversightPage from '../pages/dean/DeanAcademicOversightPage';
import DeanStudentPerformancePage from '../pages/dean/DeanStudentPerformancePage';
import DeanReportsPage from '../pages/dean/DeanReportsPage';
import DeanApprovalsPage from '../pages/dean/DeanApprovalsPage';

export const AppRoutes = () => {
  return (
    <Router>
      <Routes>
        {/* Public Routes */}
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/unauthorized" element={<UnauthorizedPage />} />

        {/* Protected Routes */}
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <DashboardPage />
            </ProtectedRoute>
          }
        />

        {/* Admin Routes */}
        <Route
          path="/admin/dashboard"
          element={
            <ProtectedRoute requiredRoles={['system_admin', 'university_admin']}>
              <AdminDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/users"
          element={
            <ProtectedRoute requiredRoles={['system_admin', 'university_admin']}>
              <UsersPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/settings"
          element={
            <ProtectedRoute requiredRoles="system_admin">
              <SettingsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/academic-structure"
          element={
            <ProtectedRoute requiredRoles="university_admin">
              <AcademicStructurePage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/academic-calendar"
          element={
            <ProtectedRoute requiredRoles="university_admin">
              <AcademicCalendarPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/curriculum"
          element={
            <ProtectedRoute requiredRoles="university_admin">
              <CurriculumPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/reports"
          element={
            <ProtectedRoute requiredRoles="university_admin">
              <ReportsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/communication"
          element={
            <ProtectedRoute requiredRoles="university_admin">
              <CommunicationPage />
            </ProtectedRoute>
          }
        />

        {/* Student Routes */}
        <Route
          path="/student/dashboard"
          element={
            <ProtectedRoute requiredRoles="student">
              <StudentDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/student/results"
          element={
            <ProtectedRoute requiredRoles="student">
              <ResultsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/student/gpa"
          element={
            <ProtectedRoute requiredRoles="student">
              <GpaPage />
            </ProtectedRoute>
          }
        />

        {/* Lecturer Routes */}
        <Route
          path="/lecturer/dashboard"
          element={
            <ProtectedRoute requiredRoles="lecturer">
              <LecturerDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/lecturer/scores"
          element={
            <ProtectedRoute requiredRoles="lecturer">
              <ScoresPage />
            </ProtectedRoute>
          }
        />

        {/* HOD / Dean Routes */}
        <Route
          path="/hod/review"
          element={
            <ProtectedRoute requiredRoles={['hod', 'dean']}>
              <HodReviewPage />
            </ProtectedRoute>
          }
        />

        {/* Exam Officer Routes */}
        <Route
          path="/exam-officer/dashboard"
          element={
            <ProtectedRoute requiredRoles="exam_officer">
              <ExamOfficerDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/exam-officer/registration-approvals"
          element={
            <ProtectedRoute requiredRoles="exam_officer">
              <ExamOfficerRegistrationApprovalsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/exam-officer/registration-reports"
          element={
            <ProtectedRoute requiredRoles="exam_officer">
              <ExamOfficerRegistrationReportsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/exam-officer/approve-results"
          element={
            <ProtectedRoute requiredRoles="exam_officer">
              <ExamOfficerApproveResultsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/exam-officer/compile-results"
          element={
            <ProtectedRoute requiredRoles="exam_officer">
              <ExamOfficerCompileResultsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/exam-officer/moderate-results"
          element={
            <ProtectedRoute requiredRoles="exam_officer">
              <ExamOfficerModerateResultsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/exam-officer/validate-results"
          element={
            <ProtectedRoute requiredRoles="exam_officer">
              <ExamOfficerValidateResultsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/exam-officer/publish-results"
          element={
            <ProtectedRoute requiredRoles="exam_officer">
              <ExamOfficerPublishResultsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/exam-officer/results-processing"
          element={
            <ProtectedRoute requiredRoles="exam_officer">
              <ExamOfficerResultsProcessingPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/exam-officer/transcripts"
          element={
            <ProtectedRoute requiredRoles="exam_officer">
              <ExamOfficerTranscriptsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/exam-officer/graduation"
          element={
            <ProtectedRoute requiredRoles="exam_officer">
              <ExamOfficerGraduationPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/exam-officer/records"
          element={
            <ProtectedRoute requiredRoles="exam_officer">
              <ExamOfficerRecordsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/exam-officer/reports"
          element={
            <ProtectedRoute requiredRoles="exam_officer">
              <ExamOfficerReportsPage />
            </ProtectedRoute>
          }
        />

        {/* Dean Routes */}
        <Route
          path="/dean/dashboard"
          element={
            <ProtectedRoute requiredRoles="dean">
              <DeanDashboardPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/dean/faculty-management"
          element={
            <ProtectedRoute requiredRoles="dean">
              <DeanFacultyManagementPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/dean/academic-oversight"
          element={
            <ProtectedRoute requiredRoles="dean">
              <DeanAcademicOversightPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/dean/student-performance"
          element={
            <ProtectedRoute requiredRoles="dean">
              <DeanStudentPerformancePage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/dean/reports"
          element={
            <ProtectedRoute requiredRoles="dean">
              <DeanReportsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/dean/approvals"
          element={
            <ProtectedRoute requiredRoles="dean">
              <DeanApprovalsPage />
            </ProtectedRoute>
          }
        />

        {/* Default Route */}
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </Router>
  );
};

export default AppRoutes;
