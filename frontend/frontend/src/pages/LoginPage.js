/**
 * Login Page
 * Secure login with SLUGHub branding
 */

import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import AuthLayout from '../layouts/AuthLayout';
import { useAuthContext } from '../store/AuthContext';
import { ErrorAlert } from '../components';
import '../styles/pages.css';
import '../styles/auth.css';

export const LoginPage = () => {
  const [formData, setFormData] = useState({ username: '', password: '' });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const { login, isAuthenticated } = useAuthContext();
  const navigate = useNavigate();

  // Redirect if already authenticated
  useEffect(() => {
    if (isAuthenticated) {
      navigate('/dashboard');
    }
  }, [isAuthenticated, navigate]);

  // Load remembered username if it exists
  useEffect(() => {
    const rememberedUsername = localStorage.getItem('remembered_username');
    if (rememberedUsername) {
      setFormData(prev => ({ ...prev, username: rememberedUsername }));
      setRememberMe(true);
    }
  }, []);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
    if (error) setError('');
  };

  const handleRememberMe = (e) => {
    setRememberMe(e.target.checked);
    if (!e.target.checked) {
      localStorage.removeItem('remembered_username');
    }
  };

  const validateForm = () => {
    if (!formData.username.trim()) {
      setError('Username or email is required');
      return false;
    }
    if (!formData.password) {
      setError('Password is required');
      return false;
    }
    if (formData.password.length < 6) {
      setError('Password must be at least 6 characters');
      return false;
    }
    return true;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!validateForm()) {
      return;
    }

    setError('');
    setLoading(true);

    try {
      await login(formData);
      
      // Remember username if checked
      if (rememberMe) {
        localStorage.setItem('remembered_username', formData.username);
      }
      
      navigate('/dashboard');
    } catch (err) {
      const errorMsg = typeof err === 'string' 
        ? err 
        : err?.detail || err?.message || 'Login failed. Please check your credentials.';
      setError(errorMsg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout>
      <div className="login-container">
        {/* Logo and Branding */}
        <div className="auth-branding">
          <img 
            src="/slughub.png" 
            alt="SLUGHub Logo" 
            className="auth-logo"
          />
          <h1>SLUGHub</h1>
          <p className="auth-tagline">Academic Grading System</p>
        </div>

        {/* Login Form */}
        <form onSubmit={handleSubmit} className="login-form" noValidate>
          {error && (
            <ErrorAlert 
              message={error} 
              onClose={() => setError('')}
            />
          )}
          
          <div className="form-group">
            <label htmlFor="username">Username or Email</label>
            <div className="input-wrapper">
              <input
                id="username"
                type="text"
                name="username"
                value={formData.username}
                onChange={handleChange}
                placeholder="Enter your username or email"
                required
                disabled={loading}
                className="form-input"
                autoComplete="username"
              />
              <span className="input-icon">👤</span>
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="password">Password</label>
            <div className="input-wrapper">
              <input
                id="password"
                type={showPassword ? 'text' : 'password'}
                name="password"
                value={formData.password}
                onChange={handleChange}
                placeholder="Enter your password"
                required
                disabled={loading}
                className="form-input"
                autoComplete="current-password"
              />
              <button
                type="button"
                className="toggle-password"
                onClick={() => setShowPassword(!showPassword)}
                disabled={loading}
                title={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? '🙈' : '👁️'}
              </button>
            </div>
          </div>

          <div className="form-options">
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={rememberMe}
                onChange={handleRememberMe}
                disabled={loading}
              />
              <span>Remember me</span>
            </label>
            <Link to="/reset-password" className="forgot-password-link">
              Forgot password?
            </Link>
          </div>

          <button 
            type="submit" 
            disabled={loading} 
            className="btn-login"
          >
            {loading ? (
              <>
                <span className="spinner"></span>
                Logging in...
              </>
            ) : (
              'Login'
            )}
          </button>

          <div className="form-divider">
            <span>New to SLUGHub?</span>
          </div>

          <Link to="/register" className="btn-register">
            Create an account
          </Link>

          {/* Help Text */}
          <div className="auth-help">
            <p>Need help? Contact:</p>
            <p className="help-contact">support@slughub.edu</p>
          </div>
        </form>

        {/* Security Notice */}
        <div className="security-notice">
          <span>🔒</span>
          <p>
            Your login credentials are secure and encrypted. 
            Never share your password with anyone.
          </p>
        </div>
      </div>
    </AuthLayout>
  );
};

export default LoginPage;
