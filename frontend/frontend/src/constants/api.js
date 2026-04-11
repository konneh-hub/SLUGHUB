/**
 * API Constants
 */

export const API_ENDPOINTS = {
  // Auth
  REGISTER: '/register/',
  LOGIN: '/token/',
  LOGOUT: '/logout/',
  REFRESH_TOKEN: '/token/refresh/',

  // Users
  USERS: '/users/',
  ROLES: '/roles/',

  // Universities
  UNIVERSITIES: '/universities/',
  GRADING_CONFIGS: '/university-grading-configs/',

  // Academics
  SEMESTERS: '/semesters/',
  COURSES: '/courses/',

  // Results
  COURSE_RESULTS: '/course-results/',
  SEMESTER_RESULTS: '/semester-results/',
  STUDENT_GPA: '/student/gpa/',
  CGPA_BREAKDOWN: '/student/cgpa-breakdown/',

  // System
  DASHBOARD: '/admin-dashboard/',
  SYSTEM_SETTINGS: '/system-settings/',
  AUDIT_LOGS: '/audit-logs/',
  NOTIFICATIONS: '/notifications/',
};

export const HTTP_STATUS = {
  OK: 200,
  CREATED: 201,
  BAD_REQUEST: 400,
  UNAUTHORIZED: 401,
  FORBIDDEN: 403,
  NOT_FOUND: 404,
  INTERNAL_ERROR: 500,
};

export const API_TIMEOUT = 10000; // milliseconds
