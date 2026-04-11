/**
 * Register Page
 * Self-registration with SLUGHub branding and security
 */

import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import AuthLayout from '../layouts/AuthLayout';
import { useAuthContext } from '../store/AuthContext';
import { ErrorAlert, SuccessAlert } from '../components';
import { validateForm, validatePassword } from '../utils/validation';
import '../styles/pages.css';
import '../styles/auth.css';

export const RegisterPage = () => {
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    password: '',
    confirmPassword: '',
    firstName: '',
    lastName: '',
    idNumber: '',
  });
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [agreedToTerms, setAgreedToTerms] = useState(false);
  const { register } = useAuthContext();
  const navigate = useNavigate();

  const validationRules = {
    firstName: { required: true, minLength: 2, label: 'First Name' },
    lastName: { required: true, minLength: 2, label: 'Last Name' },
    username: { required: true, minLength: 3, maxLength: 30, label: 'Username' },
    email: { required: true, type: 'email' },
    password: { required: true, type: 'password' },
    idNumber: { required: true, label: 'Student / Staff ID' },
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
    if (errors[name]) {
      setErrors(prev => ({ ...prev, [name]: '' }));
    }
  };

  const handleTermsChange = (e) => {
    setAgreedToTerms(e.target.checked);
    if (errors.terms) {
      setErrors(prev => ({ ...prev, terms: '' }));
    }
  };

  const validateRegistrationForm = () => {
    const formErrors = validateForm(formData, validationRules);
    
    // Additional validations
    if (formData.password !== formData.confirmPassword) {
      formErrors.confirmPassword = 'Passwords do not match';
    }
    
if (!formData.idNumber.trim()) {
      formErrors.idNumber = 'Student or staff ID is required';
    }

    if (formData.password && !validatePassword(formData.password)) {
      formErrors.password = 'Password must be at least 8 characters with uppercase, lowercase, and numbers';
    }

    if (!agreedToTerms) {
      formErrors.terms = 'You must agree to the terms and conditions';
    }

    setErrors(formErrors);
    return Object.keys(formErrors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage('');

    if (!validateRegistrationForm()) {
      return;
    }

    setLoading(true);
    try {
      const registrationData = {
        username: formData.username,
        email: formData.email,
        first_name: formData.firstName,
        last_name: formData.lastName,
        password: formData.password,
      };

      if (formData.idNumber) {
        registrationData.id_number = formData.idNumber;
      }

      await register(registrationData);
      setMessage('Registration successful! Redirecting to dashboard...');
      setTimeout(() => navigate('/dashboard'), 2000);
    } catch (err) {
      const errorMsg = typeof err === 'string' 
        ? err 
        : err?.detail || err?.message || 'Registration failed. Please try again.';
      setErrors({ submit: errorMsg });
    } finally {
      setLoading(false);
    }
  };

  const passwordStrength = formData.password ? validatePassword(formData.password) : null;

  return (
    <AuthLayout>
      <div className="register-container">
        {/* Logo and Branding */}
        <div className="auth-branding">
          <img 
            src="/slughub.png" 
            alt="SLUGHub Logo" 
            className="auth-logo"
          />
          <h1>Join SLUGHub</h1>
          <p className="auth-tagline">Create your account</p>
        </div>

        {/* Registration Form */}
        <form onSubmit={handleSubmit} className="register-form" noValidate>
          {message && <SuccessAlert message={message} />}
          {errors.submit && <ErrorAlert message={errors.submit} onClose={() => setErrors({})} />}
          
          <div className="form-row">
            <div className="form-group">
              <label htmlFor="firstName">First Name *</label>
              <input
                id="firstName"
                type="text"
                name="firstName"
                value={formData.firstName}
                onChange={handleChange}
                placeholder="First name"
                disabled={loading}
                className={errors.firstName ? 'error' : ''}
              />
              {errors.firstName && <span className="error-text">{errors.firstName}</span>}
            </div>

            <div className="form-group">
              <label htmlFor="lastName">Last Name *</label>
              <input
                id="lastName"
                type="text"
                name="lastName"
                value={formData.lastName}
                onChange={handleChange}
                placeholder="Last name"
                disabled={loading}
                className={errors.lastName ? 'error' : ''}
              />
              {errors.lastName && <span className="error-text">{errors.lastName}</span>}
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="username">Username *</label>
            <input
              id="username"
              type="text"
              name="username"
              value={formData.username}
              onChange={handleChange}
              placeholder="Choose a username (3-30 characters)"
              disabled={loading}
              className={errors.username ? 'error' : ''}
              autoComplete="username"
            />
            {errors.username && <span className="error-text">{errors.username}</span>}
            {formData.username && (
              <span className="hint">Available: {formData.username}</span>
            )}
          </div>

          <div className="form-group">
            <label htmlFor="email">Email Address *</label>
            <input
              id="email"
              type="email"
              name="email"
              value={formData.email}
              onChange={handleChange}
              placeholder="Enter your email"
              disabled={loading}
              className={errors.email ? 'error' : ''}
              autoComplete="email"
            />
            {errors.email && <span className="error-text">{errors.email}</span>}
          </div>

          <div className="form-group">
            <label htmlFor="idNumber">Student / Staff ID *</label>
            <input
              id="idNumber"
              type="text"
              name="idNumber"
              value={formData.idNumber}
              onChange={handleChange}
              placeholder="Enter your student or staff ID"
              disabled={loading}
              className={errors.idNumber ? 'error' : ''}
            />
            {errors.idNumber && <span className="error-text">{errors.idNumber}</span>}
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="password">Password *</label>
              <div className="input-wrapper">
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  name="password"
                  value={formData.password}
                  onChange={handleChange}
                  placeholder="Create a strong password"
                  disabled={loading}
                  className={errors.password ? 'error' : ''}
                  autoComplete="new-password"
                />
                <button
                  type="button"
                  className="toggle-password"
                  onClick={() => setShowPassword(!showPassword)}
                  disabled={loading}
                >
                  {showPassword ? '🙈' : '👁️'}
                </button>
              </div>
              {formData.password && (
                <div className="password-strength">
                  <div className={`strength-bar ${passwordStrength ? 'strong' : 'weak'}`}></div>
                  <span className="strength-text">
                    {passwordStrength ? 'Strong password' : 'Weak password'}
                  </span>
                </div>
              )}
              {errors.password && <span className="error-text">{errors.password}</span>}
            </div>

            <div className="form-group">
              <label htmlFor="confirmPassword">Confirm Password *</label>
              <input
                id="confirmPassword"
                type="password"
                name="confirmPassword"
                value={formData.confirmPassword}
                onChange={handleChange}
                placeholder="Confirm your password"
                disabled={loading}
                className={errors.confirmPassword ? 'error' : ''}
                autoComplete="new-password"
              />
              {errors.confirmPassword && <span className="error-text">{errors.confirmPassword}</span>}
            </div>
          </div>

          <div className="form-group checkbox-group">
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={agreedToTerms}
                onChange={handleTermsChange}
                disabled={loading}
              />
              <span>
                I agree to the <Link to="/terms">Terms and Conditions</Link> and{' '}
                <Link to="/privacy">Privacy Policy</Link> *
              </span>
            </label>
            {errors.terms && <span className="error-text">{errors.terms}</span>}
          </div>

          <button 
            type="submit" 
            disabled={loading || !agreedToTerms} 
            className="btn-register-submit"
          >
            {loading ? (
              <>
                <span className="spinner"></span>
                Creating account...
              </>
            ) : (
              'Create Account'
            )}
          </button>

          <div className="form-divider">
            <span>Already have an account?</span>
          </div>

          <Link to="/login" className="btn-login-link">
            Sign in instead
          </Link>

          {/* Requirements */}
          <div className="password-requirements">
            <p className="requirements-title">Password requirements:</p>
            <ul>
              <li>At least 8 characters long</li>
              <li>Contains uppercase letter (A-Z)</li>
              <li>Contains lowercase letter (a-z)</li>
              <li>Contains number (0-9)</li>
            </ul>
          </div>
        </form>
      </div>
    </AuthLayout>
  );
};

export default RegisterPage;
