/**
 * User Roles Constants
 */

export const USER_ROLES = {
  SYSTEM_ADMIN: 'system_admin',
  UNIVERSITY_ADMIN: 'university_admin',
  DEAN: 'dean',
  HOD: 'hod',
  LECTURER: 'lecturer',
  EXAM_OFFICER: 'exam_officer',
  STUDENT: 'student',
};

export const ROLE_LABELS = {
  system_admin: 'System Administrator',
  university_admin: 'University Administrator',
  dean: 'Dean',
  hod: 'Head of Department',
  lecturer: 'Lecturer',
  exam_officer: 'Exam Officer',
  student: 'Student',
};

export const ROLE_PERMISSIONS = {
  system_admin: ['all'],
  university_admin: ['manage_users', 'manage_university', 'view_reports'],
  dean: ['approve_results', 'view_faculty_results'],
  hod: ['submit_results', 'view_department_results'],
  lecturer: ['enter_scores', 'view_assigned_courses'],
  exam_officer: ['approve_results', 'publish_results'],
  student: ['view_own_results', 'view_gpa'],
};
