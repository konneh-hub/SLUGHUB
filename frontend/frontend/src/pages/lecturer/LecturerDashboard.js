/**
 * Lecturer Dashboard
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, StatCard, DataTable } from '../../components';
import '../../styles/pages.css';

export const LecturerDashboard = () => {
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/lecturer/dashboard/`, {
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

  const { courses_summary, total_courses, total_students, total_results, notifications } = dashboardData;

  const coursesColumns = [
    { key: 'course_code', label: 'Course Code' },
    { key: 'course_title', label: 'Course Title' },
    { key: 'credit_units', label: 'Credits' },
    { key: 'semester', label: 'Semester' },
    { key: 'students_registered', label: 'Students' },
    { key: 'results_count', label: 'Results' },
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
        <h1>Lecturer Dashboard</h1>

        {/* Stats Cards */}
        <div className="stats-grid">
          <StatCard
            title="Total Courses"
            value={total_courses}
            icon="📚"
          />
          <StatCard
            title="Total Students"
            value={total_students}
            icon="👥"
          />
          <StatCard
            title="Total Results"
            value={total_results}
            icon="📊"
          />
          <StatCard
            title="Notifications"
            value={notifications.length}
            icon="🔔"
          />
        </div>

        {/* My Courses Summary */}
        <div className="dashboard-section">
          <h2>My Courses Summary</h2>
          <DataTable
            data={courses_summary}
            columns={coursesColumns}
            emptyMessage="No courses assigned"
          />
        </div>

        {/* Recent Notifications */}
        {notifications.length > 0 && (
          <div className="dashboard-section">
            <h2>Recent Notifications</h2>
            <DataTable
              data={notifications}
              columns={notificationsColumns}
              emptyMessage="No recent notifications"
            />
          </div>
        )}

        {/* Quick Actions */}
        <div className="dashboard-section">
          <h2>Quick Actions</h2>
          <div className="action-buttons">
            <a href="/lecturer/courses" className="btn btn-primary">View My Courses</a>
            <a href="/lecturer/scores" className="btn btn-primary">Enter Scores</a>
            <a href="/lecturer/assessments" className="btn btn-primary">Manage Assessments</a>
            <a href="/lecturer/communication" className="btn btn-primary">Send Announcements</a>
          </div>
        </div>
      </div>
    </MainLayout>
  );
};

export default LecturerDashboard;
