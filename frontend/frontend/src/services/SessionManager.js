/**
 * Session Manager - Secure session handling
 * Manages authentication tokens and session lifecycle
 */

const SESSION_CONFIG = {
  TOKEN_KEY: 'access_token',
  REFRESH_TOKEN_KEY: 'refresh_token',
  USER_KEY: 'user_data',
  TIMESTAMP_KEY: 'auth_timestamp',
  SESSION_LIFETIME: 3600000, // 1 hour in milliseconds
  REFRESH_THRESHOLD: 300000, // 5 minutes before expiry
};

class SessionManager {
  /**
   * Initialize session on app startup
   */
  static initialize() {
    const token = this.getToken();
    const user = this.getUser();
    const timestamp = this.getAuthTimestamp();

    if (token && user && timestamp) {
      // Check if session is still valid
      if (this.isSessionValid(timestamp)) {
        return { token, user, valid: true };
      } else {
        // Session expired
        this.clearSession();
        return { valid: false };
      }
    }

    return { valid: false };
  }

  /**
   * Set authentication token and user data
   */
  static setAuth(token, refreshToken, user) {
    try {
      sessionStorage.setItem(SESSION_CONFIG.TOKEN_KEY, token);
      sessionStorage.setItem(SESSION_CONFIG.REFRESH_TOKEN_KEY, refreshToken || '');
      sessionStorage.setItem(SESSION_CONFIG.USER_KEY, JSON.stringify(user));
      sessionStorage.setItem(SESSION_CONFIG.TIMESTAMP_KEY, Date.now().toString());

      // Also set in localStorage for persistent login (encrypted in production)
      localStorage.setItem(SESSION_CONFIG.TOKEN_KEY, token);
      localStorage.setItem(SESSION_CONFIG.USER_KEY, JSON.stringify(user));

      return true;
    } catch (error) {
      console.error('Failed to set auth:', error);
      return false;
    }
  }

  /**
   * Get authentication token
   */
  static getToken() {
    try {
      return sessionStorage.getItem(SESSION_CONFIG.TOKEN_KEY) ||
             localStorage.getItem(SESSION_CONFIG.TOKEN_KEY);
    } catch (error) {
      return null;
    }
  }

  /**
   * Get refresh token
   */
  static getRefreshToken() {
    try {
      return sessionStorage.getItem(SESSION_CONFIG.REFRESH_TOKEN_KEY) || '';
    } catch (error) {
      return null;
    }
  }

  /**
   * Get user data
   */
  static getUser() {
    try {
      const userStr = sessionStorage.getItem(SESSION_CONFIG.USER_KEY) ||
                     localStorage.getItem(SESSION_CONFIG.USER_KEY);
      return userStr ? JSON.parse(userStr) : null;
    } catch (error) {
      return null;
    }
  }

  /**
   * Get auth timestamp
   */
  static getAuthTimestamp() {
    try {
      const timestamp = sessionStorage.getItem(SESSION_CONFIG.TIMESTAMP_KEY);
      return timestamp ? parseInt(timestamp, 10) : null;
    } catch (error) {
      return null;
    }
  }

  /**
   * Check if session is still valid
   */
  static isSessionValid(timestamp) {
    if (!timestamp) return false;
    const now = Date.now();
    const sessionAge = now - timestamp;
    return sessionAge < SESSION_CONFIG.SESSION_LIFETIME;
  }

  /**
   * Check if token needs refresh
   */
  static shouldRefreshToken(timestamp) {
    if (!timestamp) return false;
    const now = Date.now();
    const sessionAge = now - timestamp;
    return sessionAge > (SESSION_CONFIG.SESSION_LIFETIME - SESSION_CONFIG.REFRESH_THRESHOLD);
  }

  /**
   * Clear all session data
   */
  static clearSession() {
    try {
      // Clear session storage
      sessionStorage.removeItem(SESSION_CONFIG.TOKEN_KEY);
      sessionStorage.removeItem(SESSION_CONFIG.REFRESH_TOKEN_KEY);
      sessionStorage.removeItem(SESSION_CONFIG.USER_KEY);
      sessionStorage.removeItem(SESSION_CONFIG.TIMESTAMP_KEY);

      // Clear local storage
      localStorage.removeItem(SESSION_CONFIG.TOKEN_KEY);
      localStorage.removeItem(SESSION_CONFIG.USER_KEY);

      return true;
    } catch (error) {
      console.error('Failed to clear session:', error);
      return false;
    }
  }

  /**
   * Update token
   */
  static updateToken(newToken) {
    try {
      sessionStorage.setItem(SESSION_CONFIG.TOKEN_KEY, newToken);
      localStorage.setItem(SESSION_CONFIG.TOKEN_KEY, newToken);
      return true;
    } catch (error) {
      console.error('Failed to update token:', error);
      return false;
    }
  }

  /**
   * Validate session before operations
   */
  static validateSession() {
    const timestamp = this.getAuthTimestamp();
    if (!this.isSessionValid(timestamp)) {
      this.clearSession();
      return false;
    }
    return true;
  }

  /**
   * Get session info for debugging
   */
  static getSessionInfo() {
    return {
      hasToken: !!this.getToken(),
      hasUser: !!this.getUser(),
      isValid: this.isSessionValid(this.getAuthTimestamp()),
      timestamp: this.getAuthTimestamp(),
      age: Date.now() - (this.getAuthTimestamp() || 0),
    };
  }
}

export default SessionManager;
