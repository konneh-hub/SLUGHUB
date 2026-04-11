/**
 * Admin User Management Page
 */

import React, { useState } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert } from '../../components';
import userService from '../../services/userService';
import '../../styles/pages.css';

export const UsersPage = () => {
  const {
    data: usersData,
    loading: usersLoading,
    error: usersError,
    refetch: refetchUsers,
  } = useFetch('/users/');

  const {
    data: rolesData,
    loading: rolesLoading,
    error: rolesError,
  } = useFetch('/roles/');

  const {
    data: universitiesData,
    loading: universitiesLoading,
    error: universitiesError,
  } = useFetch('/universities/');

  const [formData, setFormData] = useState({
    username: '',
    email: '',
    first_name: '',
    last_name: '',
    university: '',
    roles: [],
    password: '',
    is_active: true,
  });
  const [formError, setFormError] = useState('');
  const [successMessage, setSuccessMessage] = useState('');
  const [saving, setSaving] = useState(false);

  const handleChange = (event) => {
    const { name, value, type, checked, selectedOptions } = event.target;

    if (name === 'roles') {
      const selectedRoles = Array.from(selectedOptions, (option) => option.value);
      setFormData((prev) => ({ ...prev, roles: selectedRoles }));
      return;
    }

    const fieldValue = type === 'checkbox' ? checked : value;
    setFormData((prev) => ({ ...prev, [name]: fieldValue }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setFormError('');
    setSuccessMessage('');

    if (!formData.username || !formData.email || !formData.roles.length) {
      setFormError('Username, email, and role selection are required.');
      return;
    }

    if (!formData.password) {
      setFormError('Password is required for login.');
      return;
    }

    if (formData.roles.includes('university_admin') && !formData.university) {
      setFormError('University Admin accounts must be assigned to a university.');
      return;
    }

    setSaving(true);
    try {
      await userService.createUser({
        username: formData.username,
        email: formData.email,
        first_name: formData.first_name,
        last_name: formData.last_name,
        roles: formData.roles,
        university: formData.university || null,
        password: formData.password,
        is_active: formData.is_active,
      });
      setSuccessMessage('User account created successfully. The password will be used to log in.');
      setFormData({
        username: '',
        email: '',
        first_name: '',
        last_name: '',
        university: '',
        roles: [],
        password: '',
        is_active: true,
      });
      refetchUsers();
    } catch (error) {
      setFormError(error.detail || error.message || 'Unable to create user account.');
    } finally {
      setSaving(false);
    }
  };

  const users = usersData?.results || [];
  const roles = rolesData?.results || [];
  const universities = universitiesData?.results || [];

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Manage Users</h1>
          <p>This page is available to system administrators and university administrators only.</p>
        </div>

        {(usersError || rolesError || universitiesError) && (
          <ErrorAlert message={usersError || rolesError || universitiesError} />
        )}

        <div className="form-section">
          <h2>Create User Account</h2>
          {formError && <ErrorAlert message={formError} />}
          {successMessage && <div className="alert alert-success">{successMessage}</div>}

          <form className="user-form" onSubmit={handleSubmit}>
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="username">Username *</label>
                <input
                  id="username"
                  name="username"
                  type="text"
                  value={formData.username}
                  onChange={handleChange}
                  required
                />
              </div>
              <div className="form-group">
                <label htmlFor="email">Email *</label>
                <input
                  id="email"
                  name="email"
                  type="email"
                  value={formData.email}
                  onChange={handleChange}
                  required
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label htmlFor="first_name">First Name</label>
                <input
                  id="first_name"
                  name="first_name"
                  type="text"
                  value={formData.first_name}
                  onChange={handleChange}
                />
              </div>
              <div className="form-group">
                <label htmlFor="last_name">Last Name</label>
                <input
                  id="last_name"
                  name="last_name"
                  type="text"
                  value={formData.last_name}
                  onChange={handleChange}
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label htmlFor="roles">Roles *</label>
                <select
                  id="roles"
                  name="roles"
                  multiple
                  value={formData.roles}
                  onChange={handleChange}
                  required
                  disabled={rolesLoading}
                >
                  {roles.map((role) => (
                    <option key={role.id} value={role.name}>
                      {role.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label htmlFor="university">University</label>
                <select
                  id="university"
                  name="university"
                  value={formData.university}
                  onChange={handleChange}
                  disabled={universitiesLoading}
                >
                  <option value="">Select university</option>
                  {universities.map((university) => (
                    <option key={university.id} value={university.id}>
                      {university.name}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label htmlFor="password">Password *</label>
                <input
                  id="password"
                  name="password"
                  type="password"
                  value={formData.password}
                  onChange={handleChange}
                  required
                  autoComplete="new-password"
                />
                <small>
                  This password will be used by the new account to log in to the university admin dashboard.
                </small>
              </div>
              <div className="form-group checkbox-group">
                <label htmlFor="is_active">
                  <input
                    id="is_active"
                    name="is_active"
                    type="checkbox"
                    checked={formData.is_active}
                    onChange={handleChange}
                  />
                  Active account
                </label>
              </div>
            </div>

            <button className="btn btn-primary" type="submit" disabled={saving}>
              {saving ? 'Creating...' : 'Create User'}
            </button>
          </form>
        </div>

        <div className="table-section">
          <h2>Existing Users</h2>
          {usersLoading ? (
            <LoadingSpinner />
          ) : (
            <div className="data-table-container">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Username</th>
                    <th>Email</th>
                    <th>Roles</th>
                    <th>University</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((user) => (
                    <tr key={user.id}>
                      <td>{user.username}</td>
                      <td>{user.email}</td>
                      <td>{user.roles}</td>
                      <td>{user.university || 'N/A'}</td>
                      <td>{user.is_active ? 'Active' : 'Inactive'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </MainLayout>
  );
};

export default UsersPage;
