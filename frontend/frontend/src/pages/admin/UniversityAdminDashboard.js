/**
 * University Admin Dashboard
 * Dashboard specific to university administrators
 */

import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert } from '../../components';
import '../../styles/pages.css';

export const AdminDashboard = () => {
  const navigate = useNavigate();
  const { data, loading, error, refetch } = useFetch('/admin-dashboard/');
  const stats = data?.stats || {};
  const recentActivity = data?.recent_activity || [];
  const recentNotifications = data?.recent_notifications || [];

  const [showModal, setShowModal] = useState(false);
  const [modalType, setModalType] = useState('');
  const [formData, setFormData] = useState({});
  const [formLoading, setFormLoading] = useState(false);
  const [formError, setFormError] = useState('');

  const dashboardCards = [
    { key: 'active_students', label: 'Active Students' },
    { key: 'total_courses', label: 'Total Courses' },
    { key: 'total_faculties', label: 'Total Faculties' },
    { key: 'total_departments', label: 'Total Departments' },
    { key: 'total_universities', label: 'Universities' },
    { key: 'total_users', label: 'Total Users' },
    { key: 'university_students', label: 'University Students' },
    { key: 'university_courses', label: 'University Courses' },
    { key: 'university_faculties', label: 'Faculties' },
    { key: 'university_departments', label: 'Departments' },
    { key: 'university_programs', label: 'Programs' },
    { key: 'university_staff', label: 'Staff Members' },
  ].filter(card => stats[card.key] !== undefined);

  const quickActions = [
    { label: 'Add Faculty', action: 'addFaculty' },
    { label: 'Add Department', action: 'addDepartment' },
    { label: 'Create Program', action: 'addProgram' },
    { label: 'Add Course', action: 'addCourse' },
    { label: 'Academic Structure', path: '/admin/academic-structure' },
    { label: 'Academic Calendar', path: '/admin/academic-calendar' },
    { label: 'Curriculum', path: '/admin/curriculum' },
    { label: 'Communication', path: '/admin/communication' },
    { label: 'Reports', path: '/admin/reports' },
  ];

  const handleQuickAction = (action) => {
    if (action.path) {
      navigate(action.path);
    } else {
      setModalType(action.action);
      setShowModal(true);
      setFormData({});
      setFormError('');
    }
  };

  const handleFormSubmit = async (e) => {
    e.preventDefault();
    setFormLoading(true);
    setFormError('');

    let endpoint = '';
    let payload = {};

    switch (modalType) {
      case 'addFaculty':
        endpoint = '/faculties/';
        payload = {
          name: formData.name,
          code: formData.code,
          university: formData.university,
        };
        break;
      case 'addDepartment':
        endpoint = '/departments/';
        payload = {
          name: formData.name,
          code: formData.code,
          faculty: formData.faculty,
        };
        break;
      case 'addProgram':
        endpoint = '/programs/';
        payload = {
          name: formData.name,
          code: formData.code,
          department: formData.department,
          duration: formData.duration,
          level: formData.level,
        };
        break;
      case 'addCourse':
        endpoint = '/courses/';
        payload = {
          code: formData.code,
          title: formData.title,
          department: formData.department,
          credit_units: formData.credit_units,
          level: formData.level,
        };
        break;
      default:
        return;
    }

    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}${endpoint}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
        body: JSON.stringify(payload),
      });

      if (response.ok) {
        setShowModal(false);
        refetch(); // Refresh dashboard data
      } else {
        const errorData = await response.json();
        setFormError(errorData.detail || 'An error occurred');
      }
    } catch (err) {
      setFormError('Network error occurred');
    } finally {
      setFormLoading(false);
    }
  };

  const renderModal = () => {
    if (!showModal) return null;

    let title = '';
    let fields = [];

    switch (modalType) {
      case 'addFaculty':
        title = 'Add Faculty';
        fields = [
          { name: 'name', label: 'Faculty Name', type: 'text' },
          { name: 'code', label: 'Faculty Code', type: 'text' },
          { name: 'university', label: 'University ID', type: 'number' },
        ];
        break;
      case 'addDepartment':
        title = 'Add Department';
        fields = [
          { name: 'name', label: 'Department Name', type: 'text' },
          { name: 'code', label: 'Department Code', type: 'text' },
          { name: 'faculty', label: 'Faculty ID', type: 'number' },
        ];
        break;
      case 'addProgram':
        title = 'Create Program';
        fields = [
          { name: 'name', label: 'Program Name', type: 'text' },
          { name: 'code', label: 'Program Code', type: 'text' },
          { name: 'department', label: 'Department ID', type: 'number' },
          { name: 'duration', label: 'Duration (years)', type: 'number' },
          { name: 'level', label: 'Level', type: 'number' },
        ];
        break;
      case 'addCourse':
        title = 'Add Course';
        fields = [
          { name: 'code', label: 'Course Code', type: 'text' },
          { name: 'title', label: 'Course Title', type: 'text' },
          { name: 'department', label: 'Department ID', type: 'number' },
          { name: 'credit_units', label: 'Credit Units', type: 'number' },
          { name: 'level', label: 'Level', type: 'number' },
        ];
        break;
      default:
        return null;
    }

    return (
      <div className="modal-overlay" onClick={() => setShowModal(false)}>
        <div className="modal-content" onClick={(e) => e.stopPropagation()}>
          <h2>{title}</h2>
          <form onSubmit={handleFormSubmit}>
            {fields.map(field => (
              <div key={field.name} className="form-group">
                <label>{field.label}</label>
                <input
                  type={field.type}
                  value={formData[field.name] || ''}
                  onChange={(e) => setFormData({ ...formData, [field.name]: e.target.value })}
                  required
                />
              </div>
            ))}
            {formError && <div className="error-message">{formError}</div>}
            <div className="modal-actions">
              <button type="button" onClick={() => setShowModal(false)}>Cancel</button>
              <button type="submit" disabled={formLoading}>
                {formLoading ? 'Saving...' : 'Save'}
              </button>
            </div>
          </form>
        </div>
      </div>
    );
  };

  return (
    <MainLayout>
      <div className="dashboard">
        <h1>{stats.university_students !== undefined ? 'University Admin Dashboard' : 'Admin Dashboard'}</h1>

        {error && <ErrorAlert message={error} />}
        {loading ? (
          <LoadingSpinner />
        ) : (
          <>
            <div className="stats-grid">
              {dashboardCards.map(card => (
                <div key={card.key} className="stat-card">
                  <h3>{card.label}</h3>
                  <p className="stat-value">{stats[card.key]}</p>
                </div>
              ))}
              {stats.health_status && (
                <div className="stat-card">
                  <h3>Health Status</h3>
                  <p className="stat-value">{stats.health_status}</p>
                </div>
              )}
            </div>

            <div className="dashboard-sections">
              <div className="dashboard-card">
                <h3>Quick Actions</h3>
                <div className="action-buttons">
                  {quickActions.map(action => (
                    <button
                      key={action.label}
                      className="btn btn-primary"
                      onClick={() => handleQuickAction(action)}
                    >
                      {action.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="dashboard-card">
                <h3>Recent Activity</h3>
                {recentActivity.length ? (
                  <ul className="activity-list">
                    {recentActivity.map(activity => (
                      <li key={activity.id}>
                        <strong>{activity.action}</strong> {activity.model_name} - {activity.object_repr}
                        <div className="meta">{new Date(activity.timestamp).toLocaleString()}</div>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p>No recent activity available.</p>
                )}
              </div>

              <div className="dashboard-card">
                <h3>Recent Notifications</h3>
                {recentNotifications.length ? (
                  <ul className="activity-list">
                    {recentNotifications.map(notification => (
                      <li key={notification.id}>
                        <strong>{notification.title}</strong>
                        <div className="meta">{notification.notification_type} - {new Date(notification.created_date).toLocaleString()}</div>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p>No notifications available.</p>
                )}
              </div>
            </div>
          </>
        )}
      </div>
      {renderModal()}
    </MainLayout>
  );
};

export default AdminDashboard;
