/**
 * Reports Page - University Admin
 * Displays various reports and analytics
 */

import React from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert } from '../../components';
import '../../styles/pages.css';

export const ReportsPage = () => {
  const { data: stats, loading, error } = useFetch('/admin-dashboard/');
  const { data: resultsSummary, loading: resultsLoading, error: resultsError } = useFetch('/results-summary/');

  const studentCount = stats?.stats?.active_students ?? stats?.stats?.university_students ?? 0;
  const courseCount = stats?.stats?.total_courses ?? stats?.stats?.university_courses ?? 0;
  const facultyCount = stats?.stats?.total_faculties ?? stats?.stats?.university_faculties ?? 0;
  const departmentCount = stats?.stats?.total_departments ?? stats?.stats?.university_departments ?? 0;

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Reports & Analytics</h1>
        </div>

        <div className="reports-grid">
          <div className="report-section">
            <h2>University Statistics</h2>
            {error && <ErrorAlert message={error} />}
            {loading ? (
              <LoadingSpinner />
            ) : (
              <div className="stats-grid">
                <div className="stat-card">
                  <h3>Total Students</h3>
                  <p className="stat-value">{studentCount}</p>
                </div>
                <div className="stat-card">
                  <h3>Total Courses</h3>
                  <p className="stat-value">{courseCount}</p>
                </div>
                <div className="stat-card">
                  <h3>Faculties</h3>
                  <p className="stat-value">{facultyCount}</p>
                </div>
                <div className="stat-card">
                  <h3>Departments</h3>
                  <p className="stat-value">{departmentCount}</p>
                </div>
              </div>
            )}
          </div>

          <div className="report-section">
            <h2>Results Summary</h2>
            {resultsError && <ErrorAlert message={resultsError} />}
            {resultsLoading ? (
              <LoadingSpinner />
            ) : (
              <div className="results-summary">
                <div className="summary-grid">
                  <div className="summary-card">
                    <h3>Total Results</h3>
                    <p>{resultsSummary?.total_results ?? 0}</p>
                  </div>
                  <div className="summary-card">
                    <h3>Published</h3>
                    <p>{resultsSummary?.published ?? 0}</p>
                  </div>
                  <div className="summary-card">
                    <h3>Pending</h3>
                    <p>{resultsSummary?.pending ?? 0}</p>
                  </div>
                  <div className="summary-card">
                    <h3>Average GPA</h3>
                    <p>{resultsSummary?.average_gpa ?? 0}</p>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </MainLayout>
  );
};

export default ReportsPage;