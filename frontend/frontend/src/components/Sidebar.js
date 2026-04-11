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
    { label: 'My Results', path: '/student/results', roles: ['student'] },
    { label: 'My GPA', path: '/student/gpa', roles: ['student'] },
    { label: 'Enter Scores', path: '/lecturer/scores', roles: ['lecturer'] },
    { label: 'Review Results', path: '/hod/review', roles: ['hod', 'dean'] },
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
