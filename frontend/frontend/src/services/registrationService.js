import apiClient from './api';

const registrationService = {
  getRegistrations: async (filters = {}) => {
    try {
      const response = await apiClient.get('/course-registrations/', { params: filters });
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },

  approveRegistration: async (registrationId) => {
    try {
      const response = await apiClient.post(`/course-registrations/${registrationId}/approve/`);
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },

  rejectRegistration: async (registrationId, rejectionReason) => {
    try {
      const response = await apiClient.post(`/course-registrations/${registrationId}/reject/`, {
        rejection_reason: rejectionReason,
      });
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  },
};

export default registrationService;
