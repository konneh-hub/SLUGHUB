/**
 * Lecturer Assessments Page
 */

import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const LecturerAssessmentsPage = () => {
  const { courseId } = useParams();
  const [assessmentData, setAssessmentData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [uploadForm, setUploadForm] = useState({
    type: 'assignment',
    title: '',
    file: null
  });

  useEffect(() => {
    if (courseId) {
      fetchAssessments();
    }
  }, [courseId]);

  const fetchAssessments = async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/lecturer/assessments/${courseId}/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setAssessmentData(data);
      } else {
        const errorData = await response.json().catch(() => null);
        throw new Error(errorData?.error || 'Failed to fetch assessments');
      }
    } catch (err) {
      console.error('Error fetching assessments:', err);
      setError('Could not load assessments.');
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (e) => {
    e.preventDefault();

    if (!uploadForm.title || !uploadForm.file) {
      setError('Please provide title and select a file');
      return;
    }

    const formData = new FormData();
    formData.append('type', uploadForm.type);
    formData.append('title', uploadForm.title);
    formData.append('file', uploadForm.file);

    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/lecturer/assessments/${courseId}/`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
        body: formData,
      });

      if (response.ok) {
        setUploadForm({ type: 'assignment', title: '', file: null });
        fetchAssessments(); // Refresh data
        setError('');
      } else {
        const errorData = await response.json().catch(() => null);
        throw new Error(errorData?.error || 'Failed to upload assessment');
      }
    } catch (err) {
      console.error('Error uploading assessment:', err);
      setError('Could not upload assessment.');
    }
  };

  if (loading) return (
    <MainLayout>
      <LoadingSpinner />
    </MainLayout>
  );

  if (error && !assessmentData) return (
    <MainLayout>
      <ErrorAlert message={error} />
    </MainLayout>
  );

  if (!assessmentData) return (
    <MainLayout>
      <ErrorAlert message="No assessment data available" />
    </MainLayout>
  );

  const { course, assessments } = assessmentData;

  return (
    <MainLayout>
      <div className="page-container">
        <h1>Assessments</h1>

        <div className="course-header">
          <h2>{course.code} - {course.title}</h2>
        </div>

        {error && <ErrorAlert message={error} />}

        {/* Upload Form */}
        <div className="upload-section">
          <h3>Upload Assessment</h3>
          <form onSubmit={handleFileUpload} className="upload-form">
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="assessmentType">Type:</label>
                <select
                  id="assessmentType"
                  value={uploadForm.type}
                  onChange={(e) => setUploadForm({...uploadForm, type: e.target.value})}
                >
                  <option value="assignment">Assignment</option>
                  <option value="quiz">Quiz</option>
                  <option value="ca">Continuous Assessment</option>
                </select>
              </div>
              <div className="form-group">
                <label htmlFor="assessmentTitle">Title:</label>
                <input
                  type="text"
                  id="assessmentTitle"
                  value={uploadForm.title}
                  onChange={(e) => setUploadForm({...uploadForm, title: e.target.value})}
                  placeholder="Enter assessment title"
                  required
                />
              </div>
            </div>
            <div className="form-group">
              <label htmlFor="assessmentFile">File:</label>
              <input
                type="file"
                id="assessmentFile"
                onChange={(e) => setUploadForm({...uploadForm, file: e.target.files[0]})}
                accept=".pdf,.doc,.docx,.txt"
                required
              />
            </div>
            <button type="submit" className="btn btn-primary">
              Upload Assessment
            </button>
          </form>
        </div>

        {/* Existing Assessments */}
        <div className="assessments-section">
          <h3>Continuous Assessment (CA)</h3>
          {assessments.continuous_assessment && assessments.continuous_assessment.length > 0 ? (
            <DataTable
              data={assessments.continuous_assessment}
              columns={[
                { key: 'title', label: 'Title' },
                { key: 'uploaded_date', label: 'Uploaded Date' },
                { key: 'actions', label: 'Actions' }
              ]}
              emptyMessage="No CA assessments uploaded"
            />
          ) : (
            <p>No continuous assessments uploaded yet.</p>
          )}

          <h3>Assignments</h3>
          {assessments.assignments && assessments.assignments.length > 0 ? (
            <DataTable
              data={assessments.assignments}
              columns={[
                { key: 'title', label: 'Title' },
                { key: 'due_date', label: 'Due Date' },
                { key: 'uploaded_date', label: 'Uploaded Date' },
                { key: 'actions', label: 'Actions' }
              ]}
              emptyMessage="No assignments uploaded"
            />
          ) : (
            <p>No assignments uploaded yet.</p>
          )}

          <h3>Quizzes/Tests</h3>
          {assessments.quizzes && assessments.quizzes.length > 0 ? (
            <DataTable
              data={assessments.quizzes}
              columns={[
                { key: 'title', label: 'Title' },
                { key: 'duration', label: 'Duration' },
                { key: 'uploaded_date', label: 'Uploaded Date' },
                { key: 'actions', label: 'Actions' }
              ]}
              emptyMessage="No quizzes uploaded"
            />
          ) : (
            <p>No quizzes uploaded yet.</p>
          )}
        </div>
      </div>
    </MainLayout>
  );
};