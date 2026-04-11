/**
 * Enhanced Authentication Theme
 * SLUGHub branding colors
 */

export const SLUGHUB_THEME = {
  colors: {
    primary: '#003D7A',        // Navy blue
    secondary: '#00A9CE',      // Cyan blue
    accent: '#FFB81C',         // Gold accent
    success: '#4CAF50',
    danger: '#F44336',
    warning: '#FF9800',
    light: '#F5F7FA',
    dark: '#1A1A1A',
    gray: '#999999',
    border: '#E0E0E0',
    background: '#FFFFFF',
  },
  gradients: {
    primary: 'linear-gradient(135deg, #003D7A 0%, #00A9CE 100%)',
    secondary: 'linear-gradient(135deg, #00A9CE 0%, #003D7A 100%)',
    light: 'linear-gradient(135deg, #F5F7FA 0%, #FFFFFF 100%)',
  },
  shadows: {
    light: '0 2px 8px rgba(0, 0, 0, 0.1)',
    medium: '0 4px 16px rgba(0, 0, 0, 0.15)',
    heavy: '0 8px 32px rgba(0, 0, 0, 0.2)',
  },
};

export const AUTH_MESSAGES = {
  LOGIN_SUCCESS: 'Login successful! Redirecting...',
  LOGIN_FAILED: 'Invalid credentials. Please try again.',
  REGISTER_SUCCESS: 'Registration successful! Please log in.',
  REGISTER_FAILED: 'Registration failed. Please check your information.',
  SESSION_EXPIRED: 'Your session has expired. Please log in again.',
  UNAUTHORIZED: 'You do not have permission to access this resource.',
  NETWORK_ERROR: 'Network error. Please check your connection.',
};

export default SLUGHUB_THEME;
