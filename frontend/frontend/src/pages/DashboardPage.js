/**
 * Dashboard Page
 * Redirect to role-specific dashboard
 */

import React from 'react';
import { Navigate } from 'react-router-dom';
import { useAuthContext } from '../store/AuthContext';
import { LoadingSpinner } from '../components';

export const DashboardPage = () => {
  const { user, loading } = useAuthContext();

  if (loading) {
    return <LoadingSpinner />;
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  const roles = user.roles?.map(r => r.name) || [];

  // Route to appropriate dashboard based on role
  if (roles.includes('system_admin') || roles.includes('university_admin')) {
    return <Navigate to="/admin/dashboard" replace />;
  } else if (roles.includes('student')) {
    return <Navigate to="/student/dashboard" replace />;
  } else if (roles.includes('lecturer')) {
    return <Navigate to="/lecturer/dashboard" replace />;
  } else if (roles.includes('hod')) {
    return <Navigate to="/hod/dashboard" replace />;
  } else if (roles.includes('dean')) {
    return <Navigate to="/dean/dashboard" replace />;
  } else if (roles.includes('exam_officer')) {
    return <Navigate to="/exam-officer/dashboard" replace />;
  }

  return <Navigate to="/login" replace />;
};

export default DashboardPage;
