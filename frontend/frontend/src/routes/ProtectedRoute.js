/**
 * Protected Route Component
 * Restricts access based on authentication and user roles
 */

import React from 'react';
import { Navigate } from 'react-router-dom';
import { useAuthContext } from '../store/AuthContext';
import { canAccessResource } from '../utils/rbac';

export const ProtectedRoute = ({ children, requiredRoles = null }) => {
  const { isAuthenticated, user, loading } = useAuthContext();

  if (loading) {
    return <div>Loading...</div>;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (requiredRoles) {
    const userRoles = user?.roles?.map(r => r.name) || [];
    if (!canAccessResource(userRoles, requiredRoles)) {
      return <Navigate to="/unauthorized" replace />;
    }
  }

  return children;
};

export default ProtectedRoute;
