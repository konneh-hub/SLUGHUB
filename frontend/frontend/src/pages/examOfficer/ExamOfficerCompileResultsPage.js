import React, { useState } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import resultService from '../../services/resultService';
import '../../styles/pages.css';

export const ExamOfficerCompileResultsPage = () => {
  const { data, loading, error, refetch } = useFetch('/course-results/?status=draft');
  const [selectedResults, setSelectedResults] = useState([]);
  const [actionLoading, setActionLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState('');

  const results = data?.results || [];

  const columns = [
    { key: 'course_code', header: 'Course Code' },
    { key: 'course_title', header: 'Course Title' },
    { key: 'student_name', header: 'Student' },
    { key: 'semester_name', header: 'Semester' },
    { key: 'ca_score', header: 'CA Score' },
    { key: 'exam_score', header: 'Exam Score' },
    { key: 'status', header: 'Status' },
  ];

  const handleSelectResult = (resultId) => {
    setSelectedResults(prev =>
      prev.includes(resultId)
        ? prev.filter(id => id !== resultId)
        : [...prev, resultId]
    );
  };

  const handleCompile = async () => {
    if (!selectedResults.length) return;
    setActionLoading(true);
    setActionMessage('');

    try {
      await Promise.all(selectedResults.map(id => resultService.submitForReview(id)));
      setActionMessage(`Submitted ${selectedResults.length} result(s) for review.`);
      setSelectedResults([]);
      refetch();
    } catch (err) {
      setActionMessage(`Error compiling results: ${err.detail || err.message || err}`);
    } finally {
      setActionLoading(false);
    }
  };

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Compile Results</h1>
          <p>Gather draft results and submit them for formal review.</p>
        </div>

        {error && <ErrorAlert message={error} />}
        {actionMessage && (
          <div className={`alert ${actionMessage.includes('Error') ? 'alert-error' : 'alert-success'}`}>
            {actionMessage}
          </div>
        )}

        <div className="page-actions">
          <button className="btn btn-primary" onClick={handleCompile} disabled={!selectedResults.length || actionLoading}>
            {actionLoading ? 'Submitting...' : `Submit Selected (${selectedResults.length})`}
          </button>
        </div>

        {loading ? (
          <LoadingSpinner />
        ) : (
          <DataTable
            data={results}
            columns={columns}
            emptyMessage="No draft results available"
            selectable
            selectedItems={selectedResults}
            onSelectItem={handleSelectResult}
          />
        )}
      </div>
    </MainLayout>
  );
};

export default ExamOfficerCompileResultsPage;
