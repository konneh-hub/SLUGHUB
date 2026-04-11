/**
 * Result Service
 * Handles course results, grades, and GPA-related API calls
 */

import apiClient from './api';

const resultService = {
  /**
   * Get course results
   */
  getCourseResults: async (filters = {}) => {
    try {
      const response = await apiClient.get('/course-results/', { params: filters });
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },

  /**
   * Get course result by ID
   */
  getCourseResult: async (resultId) => {
    try {
      const response = await apiClient.get(`/course-results/${resultId}/`);
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },

  /**
   * Submit scores for a course result
   */
  submitScores: async (resultId, scores) => {
    try {
      const response = await apiClient.post(`/course-results/${resultId}/submit_scores/`, scores);
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },

  /**
   * Submit result for review (HOD)
   */
  submitForReview: async (resultId) => {
    try {
      const response = await apiClient.post(`/course-results/${resultId}/submit_for_review/`);
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },

  /**
   * Dean approve result
   */
  deanApprove: async (resultId) => {
    try {
      const response = await apiClient.post(`/course-results/${resultId}/dean_approve/`);
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },

  /**
   * Exam officer approve result
   */
  examOfficerApprove: async (resultId) => {
    try {
      const response = await apiClient.post(`/course-results/${resultId}/approve/`);
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },

  /**
   * Publish result
   */
  publishResult: async (resultId) => {
    try {
      const response = await apiClient.post(`/course-results/${resultId}/publish/`);
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },

  /**
   * Get student GPA
   */
  getStudentGPA: async () => {
    try {
      const response = await apiClient.get('/student/gpa/');
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },

  /**
   * Get student CGPA breakdown
   */
  getStudentCGPABreakdown: async () => {
    try {
      const response = await apiClient.get('/student/cgpa-breakdown/');
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },

  /**
   * Get semester results
   */
  getSemesterResults: async (filters = {}) => {
    try {
      const response = await apiClient.get('/semester-results/', { params: filters });
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },
};

export default resultService;
