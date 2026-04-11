/**
 * Lecturer Results Summary Page
 */

import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const LecturerResultsSummaryPage = () => {
  const { courseId } = useParams();
  const [summaryData, setSummaryData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (courseId) {
      fetchResultsSummary();
    }
  }, [courseId]);

  const fetchResultsSummary = async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/lecturer/results-summary/${courseId}/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setSummaryData(data);
      } else {
        const errorData = await response.json().catch(() => null);
        throw new Error(errorData?.error || 'Failed to fetch results summary');
      }
    } catch (err) {
      console.error('Error fetching results summary:', err);
      setError('Could not load results summary.');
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

  if (!summaryData) return (
    <MainLayout>
      <ErrorAlert message="No summary data available" />
    </MainLayout>
  );

  const { course, total_students, results, statistics } = summaryData;

  const resultsColumns = [
    { key: 'student_name', label: 'Student Name' },
    { key: 'matric_number', label: 'Matric Number' },
    { key: 'ca_score', label: 'CA Score' },
    { key: 'exam_score', label: 'Exam Score' },
    { key: 'total_score', label: 'Total Score' },
    { key: 'grade', label: 'Grade' },
    { key: 'status', label: 'Status' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <h1>Results Summary</h1>

        <div className="course-header">
          <h2>{course.code} - {course.title}</h2>
          <p>Total Students: {total_students}</p>
        </div>

        {/* Statistics */}
        {statistics && (
          <div className="stats-section">
            <h3>Course Statistics</h3>
            <div className="stats-grid">
              <div className="stat-card">
                <h4>Average Score</h4>
                <p className="stat-value">{statistics.average_score}%</p>
              </div>
              <div className="stat-card">
                <h4>Highest Score</h4>
                <p className="stat-value">{statistics.highest_score}%</p>
              </div>
              <div className="stat-card">
                <h4>Lowest Score</h4>
                <p className="stat-value">{statistics.lowest_score}%</p>
              </div>
              <div className="stat-card">
                <h4>Pass Rate</h4>
                <p className="stat-value">{statistics.pass_rate}%</p>
              </div>
            </div>
          </div>
        )}

        {/* Results Table */}
        <div className="results-section">
          <h3>Student Results</h3>
          <DataTable
            data={results}
            columns={resultsColumns}
            emptyMessage="No results available"
          />
        </div>

        {/* Actions */}
        <div className="actions-section">
          <h3>Actions</h3>
          <div className="action-buttons">
            <button
              className="btn btn-primary"
              onClick={() => window.print()}
            >
              Print Summary
            </button>
            <button className="btn btn-secondary">
              Export to PDF
            </button>
            <button className="btn btn-secondary">
              Export to Excel
            </button>
          </div>
        </div>
      </div>
    </MainLayout>
  );
};