/**
 * Dean Dashboard Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const DeanDashboardPage = () => {
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/dean/dashboard/`, {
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

  const { stats, recent_activity } = dashboardData;

  const departmentColumns = [
    { key: 'department', label: 'Department' },
    { key: 'code', label: 'Code' },
    { key: 'hod', label: 'HOD' },
    { key: 'total_results', label: 'Total Results' },
    { key: 'published_results', label: 'Published Results' },
    { key: 'completion_rate', label: 'Completion Rate (%)' },
  ];

  const recentActivityColumns = [
    { key: 'course__code', label: 'Course' },
    { key: 'student__first_name', label: 'Student' },
    { key: 'status', label: 'Status' },
    { key: 'submitted_date', label: 'Date' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <h1>Dean Dashboard</h1>

        {/* Faculty Overview Stats */}
        <div className="stats-grid">
          <div className="card">
            <h3>Faculty Overview</h3>
            <div className="stat-item">
              <span className="stat-label">Faculty:</span>
              <span className="stat-value">{stats.faculty_overview.faculty_name}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Departments:</span>
              <span className="stat-value">{stats.faculty_overview.total_departments}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Departments with HOD:</span>
              <span className="stat-value">{stats.faculty_overview.departments_with_hod}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Total Lecturers:</span>
              <span className="stat-value">{stats.faculty_overview.total_lecturers}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Total HODs:</span>
              <span className="stat-value">{stats.faculty_overview.total_hods}</span>
            </div>
          </div>

          <div className="card">
            <h3>Results Overview</h3>
            <div className="stat-item">
              <span className="stat-label">Total Results:</span>
              <span className="stat-value">{stats.faculty_overview.total_results}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Published Results:</span>
              <span className="stat-value">{stats.faculty_overview.published_results}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Completion Rate:</span>
              <span className="stat-value">{stats.faculty_overview.completion_rate.toFixed(1)}%</span>
            </div>
          </div>
        </div>

        {/* Department Comparison */}
        <div className="card">
          <h3>Department Performance Comparison</h3>
          <DataTable
            data={stats.department_comparison}
            columns={departmentColumns}
            emptyMessage="No department data available"
          />
        </div>

        {/* Recent Activity */}
        <div className="card">
          <h3>Recent Activity</h3>
          <DataTable
            data={recent_activity}
            columns={recentActivityColumns}
            emptyMessage="No recent activity"
          />
        </div>
      </div>
    </MainLayout>
  );
};
};