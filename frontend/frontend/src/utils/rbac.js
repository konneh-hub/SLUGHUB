/**
 * Role-based Access Control Utility
 */

export const hasRole = (userRoles, requiredRoles) => {
  if (!userRoles || !requiredRoles) return false;
  if (typeof requiredRoles === 'string') {
    return userRoles.includes(requiredRoles);
  }
  return requiredRoles.some(role => userRoles.includes(role));
};

export const hasPermission = (userRoles, requiredPermission) => {
  const ROLE_PERMISSIONS = {
    system_admin: ['all'],
    university_admin: ['manage_users', 'manage_university', 'view_reports'],
    dean: ['approve_results', 'view_faculty_results'],
    hod: ['submit_results', 'view_department_results'],
    lecturer: ['enter_scores', 'view_assigned_courses'],
    exam_officer: ['approve_results', 'publish_results'],
    student: ['view_own_results', 'view_gpa'],
  };

  if (!userRoles || !requiredPermission) return false;

  return userRoles.some(role => {
    const permissions = ROLE_PERMISSIONS[role] || [];
    return permissions.includes('all') || permissions.includes(requiredPermission);
  });
};

export const canAccessResource = (userRoles, requiredAccess) => {
  return hasRole(userRoles, requiredAccess) || hasPermission(userRoles, requiredAccess);
};
