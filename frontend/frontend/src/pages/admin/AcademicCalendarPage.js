/**
 * Academic Calendar Page - University Admin
 * Manages academic sessions and semesters
 */

import React, { useState } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const AcademicCalendarPage = () => {
  const [activeTab, setActiveTab] = useState('sessions');
  const { data: sessions, loading: sessionsLoading, error: sessionsError } = useFetch('/academic-sessions/');
  const { data: semesters, loading: semestersLoading, error: semestersError } = useFetch('/semesters/');

  const sessionColumns = [
    { key: 'name', header: 'Session Name' },
    { key: 'start_date', header: 'Start Date' },
    { key: 'end_date', header: 'End Date' },
  ];

  const semesterColumns = [
    { key: 'name', header: 'Semester Name' },
    { key: 'semester_type', header: 'Type' },
    { key: 'session_name', header: 'Session' },
    { key: 'start_date', header: 'Start Date' },
    { key: 'end_date', header: 'End Date' },
    { key: 'is_active', header: 'Active', render: (value) => value ? 'Yes' : 'No' },
  ];

  const renderContent = () => {
    switch (activeTab) {
      case 'sessions':
        return (
          <div className="data-section">
            <h2>Academic Sessions</h2>
            {sessionsError && <ErrorAlert message={sessionsError} />}
            {sessionsLoading ? (
              <LoadingSpinner />
            ) : (
              <DataTable
                data={sessions?.results || []}
                columns={sessionColumns}
                emptyMessage="No academic sessions found"
              />
            )}
          </div>
        );
      case 'semesters':
        return (
          <div className="data-section">
            <h2>Semesters</h2>
            {semestersError && <ErrorAlert message={semestersError} />}
            {semestersLoading ? (
              <LoadingSpinner />
            ) : (
              <DataTable
                data={semesters?.results || []}
                columns={semesterColumns}
                emptyMessage="No semesters found"
              />
            )}
          </div>
        );
      default:
        return null;
    }
  };

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Academic Calendar</h1>
        </div>

        <div className="tabs">
          <button
            className={`tab-button ${activeTab === 'sessions' ? 'active' : ''}`}
            onClick={() => setActiveTab('sessions')}
          >
            Sessions
          </button>
          <button
            className={`tab-button ${activeTab === 'semesters' ? 'active' : ''}`}
            onClick={() => setActiveTab('semesters')}
          >
            Semesters
          </button>
        </div>

        <div className="tab-content">
          {renderContent()}
        </div>
      </div>
    </MainLayout>
  );
};

export default AcademicCalendarPage;