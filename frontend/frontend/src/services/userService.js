/**
 * User Service
 * Handles user-related API calls
 */

import apiClient from './api';

const userService = {
  /**
   * Get all users (admin only)
   */
  getUsers: async (filters = {}) => {
    try {
      const response = await apiClient.get('/users/', { params: filters });
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },

  /**
   * Get user by ID
   */
  getUserById: async (userId) => {
    try {
      const response = await apiClient.get(`/users/${userId}/`);
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },

  /**
   * Create new user
   */
  createUser: async (userData) => {
    try {
      const response = await apiClient.post('/users/', userData);
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },

  /**
   * Update user
   */
  updateUser: async (userId, userData) => {
    try {
      const response = await apiClient.put(`/users/${userId}/`, userData);
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },

  /**
   * Delete user
   */
  deleteUser: async (userId) => {
    try {
      await apiClient.delete(`/users/${userId}/`);
      return true;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },
};

export default userService;
