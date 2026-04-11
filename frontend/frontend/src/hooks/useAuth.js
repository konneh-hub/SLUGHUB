/**
 * useAuth Hook
 * Manages authentication state and operations with session management
 */

import { useState, useCallback, useEffect } from 'react';
import authService from '../services/authService';

export const useAuth = () => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [sessionTimeRemaining, setSessionTimeRemaining] = useState(null);

  // Initialize user from localStorage and validate session
  useEffect(() => {
    const isValid = authService.validateSession();
    if (isValid) {
      const currentUser = authService.getCurrentUser();
      if (currentUser) {
        setUser(currentUser);
      }
      
      // Update session time remaining every second
      const interval = setInterval(() => {
        const remaining = authService.getSessionTimeRemaining();
        setSessionTimeRemaining(remaining);
        
        if (remaining <= 0) {
          authService.logout();
          setUser(null);
        }
      }, 1000);
      
      return () => clearInterval(interval);
    }
  }, []);

  // Track user activity to reset session timer
  useEffect(() => {
    const handleUserActivity = () => {
      if (authService.isAuthenticated()) {
        authService.resetSessionTimer();
      }
    };

    const events = ['mousedown', 'keydown', 'scroll', 'touchstart', 'click'];
    events.forEach(event => {
      document.addEventListener(event, handleUserActivity);
    });

    return () => {
      events.forEach(event => {
        document.removeEventListener(event, handleUserActivity);
      });
    };
  }, []);

  const login = useCallback(async (credentials) => {
    setLoading(true);
    setError(null);
    try {
      const data = await authService.login(credentials);
      setUser(data.user);
      return data;
    } catch (err) {
      const errorMsg = typeof err === 'string' ? err : err.detail || 'Login failed';
      setError(errorMsg);
      throw err;
    } finally {
      setLoading(false);
    }
  }, []);

  const register = useCallback(async (credentials) => {
    setLoading(true);
    setError(null);
    try {
      const data = await authService.register(credentials);
      setUser(data.user);
      return data;
    } catch (err) {
      const errorMsg = typeof err === 'string' ? err : err.detail || 'Registration failed';
      setError(errorMsg);
      throw err;
    } finally {
      setLoading(false);
    }
  }, []);

  const logout = useCallback(() => {
    authService.logout();
    setUser(null);
    setError(null);
    setSessionTimeRemaining(null);
  }, []);

  const isAuthenticated = !!user && authService.isAuthenticated();

  return {
    user,
    loading,
    error,
    login,
    register,
    logout,
    isAuthenticated,
    sessionTimeRemaining,
  };
};
