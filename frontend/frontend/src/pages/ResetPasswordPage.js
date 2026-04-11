/**
 * Reset Password Page
 */

import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import AuthLayout from '../layouts/AuthLayout';
import apiClient from '../services/api';
import { ErrorAlert, SuccessAlert } from '../components';
import '../styles/pages.css';
import '../styles/auth.css';

export const ResetPasswordPage = () => {
  const [formData, setFormData] = useState({
    email: '',
    idNumber: '',
    password: '',
    confirmPassword: '',
  });
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
    setErrors(prev => ({ ...prev, [name]: '' }));
  };

  const validate = () => {
    const nextErrors = {};

    if (!formData.email.trim()) {
      nextErrors.email = 'Email is required';
    }

    if (!formData.idNumber.trim()) {
      nextErrors.idNumber = 'Student or staff ID is required';
    }

    if (!formData.password) {
      nextErrors.password = 'Password is required';
    } else if (formData.password.length < 8) {
      nextErrors.password = 'Password must be at least 8 characters';
    }

    if (formData.password !== formData.confirmPassword) {
      nextErrors.confirmPassword = 'Passwords must match';
    }

    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage('');

    if (!validate()) {
      return;
    }

    setLoading(true);

    try {
      const response = await apiClient.post('/password-reset/', {
        email: formData.email,
        id_number: formData.idNumber,
        password: formData.password,
        confirm_password: formData.confirmPassword,
      });

      setMessage(response.data?.message || 'Password reset successful.');
      setTimeout(() => navigate('/login'), 2000);
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.response?.data?.error || error.response?.data?.non_field_errors?.[0] || error.message || 'Unable to reset password';
      setErrors({ submit: errorMsg });
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout>
      <div className="auth-panel">
        <div className="auth-branding">
          <img src="/slughub.png" alt="SLUGHub Logo" className="auth-logo" />
          <h1>Reset Password</h1>
          <p>Enter your email address, ID, and new password to reset your account.</p>
        </div>

        <form onSubmit={handleSubmit} className="auth-form" noValidate>
          {message && <SuccessAlert message={message} />}
          {errors.submit && <ErrorAlert message={errors.submit} onClose={() => setErrors({})} />}

          <div className="form-group">
            <label htmlFor="email">Email Address</label>
            <input
              id="email"
              name="email"
              type="email"
              value={formData.email}
              onChange={handleChange}
              placeholder="Enter your email"
              disabled={loading}
            />
            {errors.email && <span className="error-text">{errors.email}</span>}
          </div>

          <div className="form-group">
            <label htmlFor="idNumber">Student or Staff ID</label>
            <input
              id="idNumber"
              name="idNumber"
              type="text"
              value={formData.idNumber}
              onChange={handleChange}
              placeholder="Enter your student or staff ID"
              disabled={loading}
            />
            {errors.idNumber && <span className="error-text">{errors.idNumber}</span>}
          </div>

          <div className="form-group">
            <label htmlFor="password">New Password</label>
            <input
              id="password"
              name="password"
              type="password"
              value={formData.password}
              onChange={handleChange}
              placeholder="Create a new password"
              disabled={loading}
            />
            {errors.password && <span className="error-text">{errors.password}</span>}
          </div>

          <div className="form-group">
            <label htmlFor="confirmPassword">Confirm Password</label>
            <input
              id="confirmPassword"
              name="confirmPassword"
              type="password"
              value={formData.confirmPassword}
              onChange={handleChange}
              placeholder="Confirm your new password"
              disabled={loading}
            />
            {errors.confirmPassword && <span className="error-text">{errors.confirmPassword}</span>}
          </div>

          <button type="submit" className="btn-login" disabled={loading}>
            {loading ? 'Resetting password...' : 'Reset Password'}
          </button>

          <div className="form-footer">
            <Link to="/login">Back to login</Link>
          </div>
        </form>
      </div>
    </AuthLayout>
  );
};

export default ResetPasswordPage;
