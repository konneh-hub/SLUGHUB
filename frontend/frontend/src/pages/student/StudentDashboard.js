/**
 * Student Dashboard
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, StatCard, DataTable } from '../../components';
import { formatGPA } from '../../utils/formatting';
import '../../styles/pages.css';

export const StudentDashboard = () => {
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/student/dashboard/`, {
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

  if (loading) return (
    <MainLayout>
      <LoadingSpinner />
    </MainLayout>
  );

  if (error) return (
    <MainLayout>
      <ErrorAlert message={error} />
    </MainLayout>
  );

  if (!dashboardData) return (
    <MainLayout>
      <ErrorAlert message="No dashboard data available" />
    </MainLayout>
  );

  const { gpa, current_semester, registered_courses, notifications } = dashboardData;

  const coursesColumns = [
    { key: 'code', label: 'Course Code' },
    { key: 'title', label: 'Course Title' },
    { key: 'credit_units', label: 'Credits' },
    { key: 'lecturer', label: 'Lecturer' },
  ];

  const notificationsColumns = [
    { key: 'title', label: 'Title' },
    { key: 'message', label: 'Message' },
    { key: 'type', label: 'Type' },
    { key: 'created_at', label: 'Date' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <h1>Student Dashboard</h1>

        {/* Stats Cards */}
        <div className="stats-grid">
          <StatCard
            title="CGPA"
            value={formatGPA(gpa?.cgpa)}
            icon="🎓"
          />
          <StatCard
            title="Classification"
            value={gpa?.classification || 'N/A'}
            icon="📜"
          />
          <StatCard
            title="Current Semester"
            value={current_semester?.name || 'N/A'}
            icon="📅"
          />
          <StatCard
            title="Registered Courses"
            value={registered_courses?.length || 0}
            icon="📚"
          />
        </div>

        {/* Current Semester Courses */}
        <div className="dashboard-section">
          <h2>Current Semester Courses</h2>
          {registered_courses && registered_courses.length > 0 ? (
            <DataTable
              columns={coursesColumns}
              data={registered_courses}
              searchable={false}
              paginated={false}
            />
          ) : (
            <p>No courses registered for current semester.</p>
          )}
        </div>

        {/* Recent Notifications */}
        <div className="dashboard-section">
          <h2>Recent Notifications</h2>
          {notifications && notifications.length > 0 ? (
            <DataTable
              columns={notificationsColumns}
              data={notifications}
              searchable={false}
              paginated={false}
            />
          ) : (
            <p>No recent notifications.</p>
          )}
        </div>
      </div>
    </MainLayout>
  );
};

export default StudentDashboard;
