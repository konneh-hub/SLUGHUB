/**
 * Sidebar Component
 * Navigation menu
 */

import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuthContext } from '../store/AuthContext';
import '../styles/components.css';

export const Sidebar = () => {
  const { user } = useAuthContext();
  const [isCollapsed, setIsCollapsed] = useState(false);
  const userRoles = user?.roles?.map(r => r.name) || [];

  const menuItems = [
    { label: 'Dashboard', path: '/dashboard', roles: ['all'] },
    { label: 'Student Dashboard', path: '/student/dashboard', roles: ['student'] },
    { label: 'Course Registration', path: '/student/course-registration', roles: ['student'] },
    { label: 'My Courses', path: '/student/my-courses', roles: ['student'] },
    { label: 'Results', path: '/student/results', roles: ['student'] },
    { label: 'Attendance', path: '/student/attendance', roles: ['student'] },
    { label: 'Profile', path: '/student/profile', roles: ['student'] },
    { label: 'Communication', path: '/student/communication', roles: ['student'] },
    { label: 'Lecturer Dashboard', path: '/lecturer/dashboard', roles: ['lecturer'] },
    { label: 'My Courses', path: '/lecturer/courses', roles: ['lecturer'] },
    { label: 'Enter Scores', path: '/lecturer/scores', roles: ['lecturer'] },
    { label: 'Class Management', path: '/lecturer/class-management', roles: ['lecturer'] },
    { label: 'Assessments', path: '/lecturer/assessments/0', roles: ['lecturer'] },
    { label: 'Results Summary', path: '/lecturer/results-summary/0', roles: ['lecturer'] },
    { label: 'Communication', path: '/lecturer/communication', roles: ['lecturer'] },
    { label: 'HOD Dashboard', path: '/hod/dashboard', roles: ['hod'] },
    { label: 'Department Courses', path: '/hod/courses', roles: ['hod'] },
    { label: 'Lecturer Management', path: '/hod/lecturers', roles: ['hod'] },
    { label: 'Student Management', path: '/hod/students', roles: ['hod'] },
    { label: 'Results Review', path: '/hod/results-review', roles: ['hod'] },
    { label: 'Timetable', path: '/hod/timetable', roles: ['hod'] },
    { label: 'Reports', path: '/hod/reports', roles: ['hod'] },
    { label: 'Review Results', path: '/hod/review', roles: ['hod', 'dean'] },
    { label: 'Dean Dashboard', path: '/dean/dashboard', roles: ['dean'] },
    { label: 'Faculty Management', path: '/dean/faculty-management', roles: ['dean'] },
    { label: 'Academic Oversight', path: '/dean/academic-oversight', roles: ['dean'] },
    { label: 'Student Performance', path: '/dean/student-performance', roles: ['dean'] },
    { label: 'Dean Reports', path: '/dean/reports', roles: ['dean'] },
    { label: 'Approvals', path: '/dean/approvals', roles: ['dean'] },
    { label: 'Dashboard', path: '/exam-officer/dashboard', roles: ['exam_officer'] },
    { label: 'Approve Registrations', path: '/exam-officer/registration-approvals', roles: ['exam_officer'] },
    { label: 'Registration Reports', path: '/exam-officer/registration-reports', roles: ['exam_officer'] },
    { label: 'Approve Results', path: '/exam-officer/approve-results', roles: ['exam_officer'] },
    { label: 'Compile Results', path: '/exam-officer/compile-results', roles: ['exam_officer'] },
    { label: 'Moderate Results', path: '/exam-officer/moderate-results', roles: ['exam_officer'] },
    { label: 'Result Validation', path: '/exam-officer/validate-results', roles: ['exam_officer'] },
    { label: 'Publish Results', path: '/exam-officer/publish-results', roles: ['exam_officer'] },
    { label: 'Results Processing', path: '/exam-officer/results-processing', roles: ['exam_officer'] },
    { label: 'Transcripts', path: '/exam-officer/transcripts', roles: ['exam_officer'] },
    { label: 'Graduation', path: '/exam-officer/graduation', roles: ['exam_officer'] },
    { label: 'Academic Records', path: '/exam-officer/records', roles: ['exam_officer'] },
    { label: 'Reports', path: '/exam-officer/reports', roles: ['exam_officer'] },
    { label: 'Academic Structure', path: '/admin/academic-structure', roles: ['university_admin'] },
    { label: 'Academic Calendar', path: '/admin/academic-calendar', roles: ['university_admin'] },
    { label: 'Curriculum', path: '/admin/curriculum', roles: ['university_admin'] },
    { label: 'User Management', path: '/admin/users', roles: ['university_admin'] },
    { label: 'Reports', path: '/admin/reports', roles: ['university_admin'] },
    { label: 'Communication', path: '/admin/communication', roles: ['university_admin'] },
    { label: 'Manage Users', path: '/admin/users', roles: ['system_admin'] },
    { label: 'System Settings', path: '/admin/settings', roles: ['system_admin'] },
  ];

  const visibleItems = menuItems.filter(
    item => item.roles.includes('all') || item.roles.some(r => userRoles.includes(r))
  );

  return (
    <aside className={`sidebar ${isCollapsed ? 'collapsed' : ''}`}>
      <button 
        className="toggle-btn"
        onClick={() => setIsCollapsed(!isCollapsed)}
      >
        {isCollapsed ? '→' : '←'}
      </button>
      <nav>
        <ul>
          {visibleItems.map(item => (
            <li key={item.path}>
              <Link to={item.path} title={item.label}>
                {!isCollapsed && <span>{item.label}</span>}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
    </aside>
  );
};

export default Sidebar;
