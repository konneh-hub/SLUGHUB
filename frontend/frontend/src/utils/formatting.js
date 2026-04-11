/**
 * String and Format Utilities
 */

export const formatGPA = (gpa) => {
  if (!gpa) return '0.00';
  return parseFloat(gpa).toFixed(2);
};

export const formatDate = (dateString) => {
  if (!dateString) return '';
  const date = new Date(dateString);
  return date.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
};

export const formatDateTime = (dateString) => {
  if (!dateString) return '';
  const date = new Date(dateString);
  return date.toLocaleString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
};

export const getGradeColor = (grade) => {
  const gradeColors = {
    'A': '#4caf50',
    'B': '#8bc34a',
    'C': '#ffc107',
    'D': '#ff9800',
    'F': '#f44336',
  };
  return gradeColors[grade?.toUpperCase()] || '#999';
};

export const capitalizeFirstLetter = (string) => {
  if (!string) return '';
  return string.charAt(0).toUpperCase() + string.slice(1);
};

export const toSnakeCase = (string) => {
  return string.replace(/([A-Z])/g, '_$1').toLowerCase();
};

export const toCamelCase = (string) => {
  return string.replace(/_([a-z])/g, (g) => g[1].toUpperCase());
};
