/**
 * Student Dashboard
 */

import React from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert } from '../../components';
import { formatGPA } from '../../utils/formatting';
import '../../styles/pages.css';

export const StudentDashboard = () => {
  const { data: gpa, loading, error } = useFetch('/student/gpa/');

  return (
    <MainLayout>
      <div className="dashboard">
        <h1>Student Dashboard</h1>
        
        {error && <ErrorAlert message={error} />}
        {loading ? (
          <LoadingSpinner />
        ) : (
          <div className="student-info">
            <div className="info-card">
              <h3>CGPA</h3>
              <p className="large-text">{formatGPA(gpa?.cgpa)}</p>
            </div>
            <div className="info-card">
              <h3>Classification</h3>
              <p className="large-text">{gpa?.classification || 'N/A'}</p>
            </div>
            <div className="info-card">
              <h3>Academic Standing</h3>
              <p className="large-text">{gpa?.standing || 'Good'}</p>
            </div>
          </div>
        )}
      </div>
    </MainLayout>
  );
};

export default StudentDashboard;
