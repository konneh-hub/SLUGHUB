/**
 * HOD Dashboard Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const HODDashboardPage = () => {
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/hod/dashboard/`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          },
        });

        if (response.ok) {
          const data = await response.json();
          setDashboardData(data);
        } else {
          const errorData = await response.json().catch(() => null);
          throw new Error(errorData?.error || 'Failed to fetch dashboard data');
        }
      } catch (err) {
        console.error('Error fetching dashboard data:', err);
        setError('Could not load dashboard data.');
      } finally {
        setLoading(false);
      }
    };

    fetchDashboardData();
  }, []);

  if (loading) return <MainLayout><LoadingSpinner /></MainLayout>;
  if (error) return <MainLayout><ErrorAlert message={error} /></MainLayout>;
  if (!dashboardData) return <MainLayout><ErrorAlert message="No dashboard data available" /></MainLayout>;

  const { stats, alerts } = dashboardData;

  return (
    <MainLayout>
      <div className="page-container">
        <h1>HOD Dashboard</h1>

        {/* Department Summary Stats */}
        <div className="stats-grid">
          <div className="card">
            <h3>Department Summary</h3>
            <div className="stat-item">
              <span className="stat-label">Department:</span>
              <span className="stat-value">{stats.department_name}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Code:</span>
              <span className="stat-value">{stats.department_code}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Total Courses:</span>
              <span className="stat-value">{stats.total_courses}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Total Lecturers:</span>
              <span className="stat-value">{stats.total_lecturers}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Total Students:</span>
              <span className="stat-value">{stats.total_students}</span>
            </div>
          </div>

          <div className="card">
            <h3>Results Status</h3>
            <div className="stat-item">
              <span className="stat-label">Total Results:</span>
              <span className="stat-value">{stats.total_results}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Pending Review:</span>
              <span className="stat-value">{stats.pending_review}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Approved Results:</span>
              <span className="stat-value">{stats.approved_results}</span>
            </div>
          </div>
        </div>

        {/* Alerts & Notifications */}
        <div className="card">
          <h3>Alerts & Notifications</h3>
          {alerts && alerts.length > 0 ? (
            <div className="alerts-list">
              {alerts.map((alert, idx) => (
                <div key={idx} className={`alert alert-${alert.type}`}>
                  <span className="alert-type">[{alert.priority.toUpperCase()}]</span> {alert.message}
                </div>
              ))}
            </div>
          ) : (
            <p className="no-data">No alerts at this time</p>
          )}
        </div>
      </div>
    </MainLayout>
  );
};