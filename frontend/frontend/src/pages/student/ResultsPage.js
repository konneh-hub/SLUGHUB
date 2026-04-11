/**
 * Student Results Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import { formatGPA } from '../../utils/formatting';
import '../../styles/pages.css';

export const ResultsPage = () => {
  const [resultsData, setResultsData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [activeTab, setActiveTab] = useState('semester');

  useEffect(() => {
    fetchResults();
  }, []);

  const fetchResults = async () => {
    try {
      const [semesterResponse, transcriptResponse, gpaResponse] = await Promise.all([
        fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/student/semester-results/`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          },
        }),
        fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/student/transcript/`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          },
        }),
        fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/student/gpa/`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          },
        })
      ]);

      if (semesterResponse.ok && transcriptResponse.ok && gpaResponse.ok) {
        const semesterData = await semesterResponse.json();
        const transcriptData = await transcriptResponse.json();
        const gpaData = await gpaResponse.json();

        setResultsData({
          semester: semesterData,
          transcript: transcriptData,
          gpa: gpaData
        });
      } else {
        throw new Error('Failed to fetch results data');
      }
    } catch (err) {
      console.error('Error fetching results:', err);
      setError('Could not load your results.');
    } finally {
      setLoading(false);
    }
  };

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

  if (!resultsData) return (
    <MainLayout>
      <ErrorAlert message="No results data available" />
    </MainLayout>
  );

  const { semester, transcript, gpa } = resultsData;

  const semesterColumns = [
    { key: 'course_code', label: 'Course Code' },
    { key: 'course_title', label: 'Course Title' },
    { key: 'credit_units', label: 'Credits' },
    { key: 'ca_score', label: 'CA Score' },
    { key: 'exam_score', label: 'Exam Score' },
    { key: 'total_score', label: 'Total' },
    { key: 'grade', label: 'Grade' },
    { key: 'grade_point', label: 'Grade Point' },
  ];

  const transcriptColumns = [
    { key: 'semester', label: 'Semester' },
    { key: 'course_code', label: 'Course Code' },
    { key: 'course_title', label: 'Course Title' },
    { key: 'credit_units', label: 'Credits' },
    { key: 'grade', label: 'Grade' },
    { key: 'grade_point', label: 'Grade Point' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <h1>My Results</h1>

        {/* GPA Summary */}
        <div className="stats-grid mb-4">
          <div className="info-card">
            <h3>CGPA</h3>
            <p className="large-text">{formatGPA(gpa?.cgpa)}</p>
          </div>
          <div className="info-card">
            <h3>Classification</h3>
            <p className="large-text">{gpa?.classification || 'N/A'}</p>
          </div>
          <div className="info-card">
            <h3>Total Credits</h3>
            <p className="large-text">{transcript?.total_credits || 0}</p>
          </div>
          <div className="info-card">
            <h3>Academic Standing</h3>
            <p className="large-text">{gpa?.standing || 'Good'}</p>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="tabs">
          <button
            className={`tab-button ${activeTab === 'semester' ? 'active' : ''}`}
            onClick={() => setActiveTab('semester')}
          >
            Current Semester
          </button>
          <button
            className={`tab-button ${activeTab === 'transcript' ? 'active' : ''}`}
            onClick={() => setActiveTab('transcript')}
          >
            Full Transcript
          </button>
        </div>

        {/* Tab Content */}
        <div className="tab-content">
          {activeTab === 'semester' && (
            <div className="dashboard-section">
              <h2>Current Semester Results</h2>
              {semester && semester.length > 0 ? (
                <DataTable
                  columns={semesterColumns}
                  data={semester}
                  searchable={true}
                />
              ) : (
                <p>No results available for the current semester.</p>
              )}
            </div>
          )}

          {activeTab === 'transcript' && (
            <div className="dashboard-section">
              <h2>Full Academic Transcript</h2>
              {transcript && transcript.results && transcript.results.length > 0 ? (
                <DataTable
                  columns={transcriptColumns}
                  data={transcript.results}
                  searchable={true}
                />
              ) : (
                <p>No transcript data available.</p>
              )}

              {transcript && transcript.semester_summaries && (
                <div className="mt-4">
                  <h3>Semester GPA Summary</h3>
                  <DataTable
                    columns={[
                      { key: 'semester', label: 'Semester' },
                      { key: 'gpa', label: 'GPA' },
                      { key: 'credits', label: 'Credits' },
                      { key: 'cgpa', label: 'CGPA' },
                    ]}
                    data={transcript.semester_summaries}
                    searchable={false}
                    paginated={false}
                  />
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </MainLayout>
  );
};

export default ResultsPage;
