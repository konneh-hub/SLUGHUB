/**
 * HOD Results Review Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const HODResultsReviewPage = () => {
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [actionLoading, setActionLoading] = useState(false);

  useEffect(() => {
    fetchResults();
  }, [statusFilter]);

  const fetchResults = async () => {
    try {
      let url = `${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/hod/results-review/`;
      if (statusFilter) {
        url += `?status=${statusFilter}`;
      }

      const response = await fetch(url, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setResults(data);
      } else {
        throw new Error('Failed to fetch results');
      }
    } catch (err) {
      console.error('Error fetching results:', err);
      setError('Could not load results.');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmitResult = async (resultId) => {
    setActionLoading(true);
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/hod/results-review/`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ result_id: resultId, action: 'submit' }),
      });

      if (response.ok) {
        await fetchResults();
      } else {
        throw new Error('Failed to submit result');
      }
    } catch (err) {
      console.error('Error submitting result:', err);
      setError('Could not submit result.');
    } finally {
      setActionLoading(false);
    }
  };

  if (loading) return <MainLayout><LoadingSpinner /></MainLayout>;
  if (error) return <MainLayout><ErrorAlert message={error} /></MainLayout>;

  const resultColumns = [
    { key: 'course', label: 'Course' },
    { key: 'student', label: 'Student' },
    { key: 'ca_score', label: 'CA Score' },
    { key: 'exam_score', label: 'Exam Score' },
    { key: 'total_score', label: 'Total Score' },
    { key: 'grade', label: 'Grade' },
    { key: 'status', label: 'Status' },
    { key: 'semester', label: 'Semester' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <h1>Results Review</h1>

        {/* Status Filter */}
        <div className="card">
          <h3>Filter Results</h3>
          <div className="form-group">
            <label htmlFor="statusFilter">Filter by Status:</label>
            <select
              id="statusFilter"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">All Statuses</option>
              <option value="draft">Draft</option>
              <option value="submitted">Submitted</option>
              <option value="dean_approved">Dean Approved</option>
              <option value="approved">Approved</option>
              <option value="published">Published</option>
            </select>
          </div>
        </div>

        {/* Review Scores */}
        <div className="card">
          <h3>Review Scores</h3>
          <DataTable
            data={results}
            columns={resultColumns}
            emptyMessage="No results to review"
          />
        </div>
      </div>
    </MainLayout>
  );
};