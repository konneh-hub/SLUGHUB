/**
 * Authentication Service
 * Handles login, logout, registration, and secure token management
 */

import apiClient from './api';

const SESSION_TIMEOUT = 30 * 60 * 1000; // 30 minutes
const TOKEN_REFRESH_INTERVAL = 15 * 60 * 1000; // 15 minutes

let sessionTimer = null;
let refreshTimer = null;

const authService = {
  /**
   * Register a user
   */
  register: async (credentials) => {
    try {
      const response = await apiClient.post('/register/', credentials);
      if (response.data.access) {
        const loginTime = new Date().getTime();
        localStorage.setItem('access_token', response.data.access);
        localStorage.setItem('login_time', loginTime.toString());
        localStorage.setItem('token_expiry', (loginTime + TOKEN_REFRESH_INTERVAL).toString());

        if (response.data.refresh) {
          localStorage.setItem('refresh_token', response.data.refresh);
        }

        if (response.data.user) {
          localStorage.setItem('user', JSON.stringify(response.data.user));
        }

        authService._setupSessionManagement();
      }

      if (response.data.user) {
        localStorage.setItem('registration_timestamp', new Date().getTime().toString());
      }
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },

  /**
   * Login a user - Secure login with session management
   */
  login: async (credentials) => {
    try {
      const response = await apiClient.post('/token/', credentials);
      
      if (response.data.access) {
        const loginTime = new Date().getTime();
        
        // Store tokens securely
        localStorage.setItem('access_token', response.data.access);
        localStorage.setItem('login_time', loginTime.toString());
        localStorage.setItem('token_expiry', (loginTime + TOKEN_REFRESH_INTERVAL).toString());
        
        // Store refresh token if provided
        if (response.data.refresh) {
          localStorage.setItem('refresh_token', response.data.refresh);
        }
        
        // Store user data
        if (response.data.user) {
          localStorage.setItem('user', JSON.stringify(response.data.user));
        }
        
        // Initialize session management
        authService._setupSessionManagement();
      }
      
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },

  /**
   * Logout a user - Secure logout
   */
  logout: () => {
    // Clear all timers
    if (sessionTimer) clearTimeout(sessionTimer);
    if (refreshTimer) clearTimeout(refreshTimer);
    
    // Clear all auth data
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('user');
    localStorage.removeItem('login_time');
    localStorage.removeItem('token_expiry');
    localStorage.removeItem('registration_timestamp');
  },

  /**
   * Get current user
   */
  getCurrentUser: () => {
    try {
      const user = localStorage.getItem('user');
      return user ? JSON.parse(user) : null;
    } catch (error) {
      return null;
    }
  },

  /**
   * Check if user is authenticated
   */
  isAuthenticated: () => {
    const token = localStorage.getItem('access_token');
    const loginTime = localStorage.getItem('login_time');
    
    if (!token || !loginTime) {
      return false;
    }
    
    // Check if session has expired
    const elapsedTime = new Date().getTime() - parseInt(loginTime, 10);
    if (elapsedTime > SESSION_TIMEOUT) {
      authService.logout();
      return false;
    }
    
    return true;
  },

  /**
   * Get session time remaining in seconds
   */
  getSessionTimeRemaining: () => {
    const loginTime = localStorage.getItem('login_time');
    if (!loginTime) return 0;
    
    const elapsedTime = new Date().getTime() - parseInt(loginTime, 10);
    const remaining = SESSION_TIMEOUT - elapsedTime;
    
    return remaining > 0 ? Math.floor(remaining / 1000) : 0;
  },

  /**
   * Refresh access token
   */
  refreshToken: async () => {
    try {
      const refreshToken = localStorage.getItem('refresh_token');
      if (!refreshToken) throw new Error('No refresh token available');

      const response = await apiClient.post('/token/refresh/', {
        refresh: refreshToken,
      });

      if (response.data.access) {
        const loginTime = new Date().getTime();
        localStorage.setItem('access_token', response.data.access);
        localStorage.setItem('login_time', loginTime.toString());
        localStorage.setItem('token_expiry', (loginTime + TOKEN_REFRESH_INTERVAL).toString());
      }
      
      return response.data;
    } catch (error) {
      authService.logout();
      throw error;
    }
  },

  /**
   * Initialize session management with auto-refresh and timeout
   */
  _setupSessionManagement: () => {
    // Clear existing timers
    if (sessionTimer) clearTimeout(sessionTimer);
    if (refreshTimer) clearTimeout(refreshTimer);
    
    // Auto-refresh token
    refreshTimer = setTimeout(() => {
      authService.refreshToken().catch(() => {
        authService.logout();
        window.location.href = '/login';
      });
    }, TOKEN_REFRESH_INTERVAL);
    
    // Auto-logout on session timeout
    sessionTimer = setTimeout(() => {
      authService.logout();
      window.location.href = '/login';
    }, SESSION_TIMEOUT);
  },

  /**
   * Reset session timer (call on user activity)
   */
  resetSessionTimer: () => {
    if (authService.isAuthenticated()) {
      const loginTime = new Date().getTime();
      localStorage.setItem('login_time', loginTime.toString());
      authService._setupSessionManagement();
    }
  },

  /**
   * Get authentication headers
   */
  getAuthHeaders: () => {
    const token = localStorage.getItem('access_token');
    return token ? { Authorization: `Bearer ${token}` } : {};
  },

  /**
   * Validate session on app startup
   */
  validateSession: () => {
    if (!authService.isAuthenticated()) {
      authService.logout();
      return false;
    }
    
    authService._setupSessionManagement();
    return true;
  },
};

export default authService;
