import React, { useState } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const ExamOfficerModerateResultsPage = () => {
  const { data, loading, error } = useFetch('/course-results/?status=submitted');
  const [selectedResults, setSelectedResults] = useState([]);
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

  const handleModerate = async () => {
    if (!selectedResults.length) return;

    try {
      const promises = selectedResults.map(resultId =>
        fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/course-results/${resultId}/moderate/`, {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
            'Content-Type': 'application/json',
          },
        })
      );

      const responses = await Promise.all(promises);
      const successCount = responses.filter(r => r.ok).length;

      setActionMessage(`Successfully moderated ${successCount} out of ${selectedResults.length} result(s).`);
      setSelectedResults([]);
      
      // Refresh the data
      window.location.reload();
    } catch (err) {
      setActionMessage('Error moderating results. Please try again.');
    }
  };

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Moderate Results</h1>
          <p>Review submitted results and flag any entries needing correction.</p>
        </div>

        {error && <ErrorAlert message={error} />}
        {actionMessage && <div className="alert alert-success">{actionMessage}</div>}

        <div className="page-actions">
          <button className="btn btn-primary" onClick={handleModerate} disabled={!selectedResults.length}>
            Mark Selected as Reviewed
          </button>
        </div>

        {loading ? (
          <LoadingSpinner />
        ) : (
          <DataTable
            data={results}
            columns={columns}
            emptyMessage="No submitted results available for moderation"
            selectable
            selectedItems={selectedResults}
            onSelectItem={handleSelectResult}
          />
        )}
      </div>
    </MainLayout>
  );
};

export default ExamOfficerModerateResultsPage;
