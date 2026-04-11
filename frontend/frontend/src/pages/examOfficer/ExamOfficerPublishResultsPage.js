/**
 * Exam Officer Publish Results Page
 */

import React, { useState } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import resultService from '../../services/resultService';
import '../../styles/pages.css';

export const ExamOfficerPublishResultsPage = () => {
  const { data, loading, error, refetch } = useFetch('/course-results/?status=approved');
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

  const handlePublish = async () => {
    if (selectedResults.length === 0) return;

    setActionLoading(true);
    setActionMessage('');

    try {
      const promises = selectedResults.map(id =>
        resultService.publishResult(id)
      );

      await Promise.all(promises);
      setActionMessage(`Successfully published ${selectedResults.length} result(s)`);
      setSelectedResults([]);
      refetch();
    } catch (err) {
      setActionMessage('Error publishing results: ' + err.message);
    } finally {
      setActionLoading(false);
    }
  };

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Publish Results</h1>
          <p>Publish approved results to make them visible to students</p>
        </div>

        {error && <ErrorAlert message={error} />}
        {actionMessage && (
          <div className={`alert ${actionMessage.includes('Error') ? 'alert-error' : 'alert-success'}`}>
            {actionMessage}
          </div>
        )}

        <div className="page-actions">
          <button
            className="btn btn-primary"
            onClick={handlePublish}
            disabled={selectedResults.length === 0 || actionLoading}
          >
            {actionLoading ? 'Publishing...' : `Publish Selected (${selectedResults.length})`}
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
            emptyMessage="No results ready for publishing"
          />
        )}
      </div>
    </MainLayout>
  );
};

export default ExamOfficerPublishResultsPage;