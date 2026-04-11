/**
 * Exam Officer Approve Results Page
 */

import React, { useState } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import resultService from '../../services/resultService';
import '../../styles/pages.css';

export const ExamOfficerApproveResultsPage = () => {
  const { data, loading, error, refetch } = useFetch('/course-results/?status=dean_approved');
  const [selectedResults, setSelectedResults] = useState([]);
  const [actionLoading, setActionLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState('');

  const results = data?.results || [];

  const columns = [
    { key: 'course_code', label: 'Course Code' },
    { key: 'course_title', label: 'Course Title' },
    { key: 'student_name', label: 'Student' },
    { key: 'semester_name', label: 'Semester' },
    { key: 'ca_score', label: 'CA Score' },
    { key: 'exam_score', label: 'Exam Score' },
    { key: 'total_score', label: 'Total Score' },
    { key: 'grade', label: 'Grade' },
    { key: 'status', label: 'Status' },
  ];

  const handleSelectResult = (resultId) => {
    setSelectedResults(prev =>
      prev.includes(resultId)
        ? prev.filter(id => id !== resultId)
        : [...prev, resultId]
    );
  };

  const handleApprove = async () => {
    if (selectedResults.length === 0) return;

    setActionLoading(true);
    setActionMessage('');

    try {
      const promises = selectedResults.map(id =>
        resultService.examOfficerApprove(id)
      );

      await Promise.all(promises);
      setActionMessage(`Successfully approved ${selectedResults.length} result(s)`);
      setSelectedResults([]);
      refetch();
    } catch (err) {
      setActionMessage('Error approving results: ' + err.message);
    } finally {
      setActionLoading(false);
    }
  };

  const handleReject = async () => {
    if (selectedResults.length === 0) return;

    // For now, just show a message. In a real implementation, you'd have a reject API
    setActionMessage('Reject functionality not implemented yet');
  };

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Approve Results</h1>
          <p>Review and approve results that have been processed by deans</p>
        </div>

        {error && <ErrorAlert message={error} />}
        {actionMessage && (
          <div className={`alert ${actionMessage.includes('Error') ? 'alert-error' : 'alert-success'}`}>
            {actionMessage}
          </div>
        )}

        <div className="page-actions">
          <button
            className="btn btn-success"
            onClick={handleApprove}
            disabled={selectedResults.length === 0 || actionLoading}
          >
            {actionLoading ? 'Approving...' : `Approve Selected (${selectedResults.length})`}
          </button>
          <button
            className="btn btn-danger"
            onClick={handleReject}
            disabled={selectedResults.length === 0}
          >
            Reject Selected ({selectedResults.length})
          </button>
        </div>

        {loading ? (
          <LoadingSpinner />
        ) : (
          <DataTable
            data={results}
            columns={columns}
            selectable={true}
            selectedItems={selectedResults}
            onSelectItem={handleSelectResult}
            emptyMessage="No results pending approval"
          />
        )}
      </div>
    </MainLayout>
  );
};

export default ExamOfficerApproveResultsPage;