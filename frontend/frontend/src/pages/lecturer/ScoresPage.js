/**
 * Lecturer Exam Scores Entry Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const ScoresPage = () => {
  const [courses, setCourses] = useState([]);
  const [selectedCourse, setSelectedCourse] = useState('');
  const [results, setResults] = useState([]);
  const [loadingCourses, setLoadingCourses] = useState(true);
  const [loadingResults, setLoadingResults] = useState(false);
  const [error, setError] = useState('');
  const [editingResult, setEditingResult] = useState(null);
  const [editForm, setEditForm] = useState({ ca_score: '', exam_score: '' });

  useEffect(() => {
    const fetchCourses = async () => {
      try {
        const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/lecturer/courses/`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          },
        });

        if (response.ok) {
          const data = await response.json();
          setCourses(data);
        } else {
          throw new Error('Failed to fetch courses');
        }
      } catch (err) {
        console.error('Error fetching courses:', err);
        setError('Could not load courses.');
      } finally {
        setLoadingCourses(false);
      }
    };

    fetchCourses();
  }, []);

  const fetchResults = async (courseId) => {
    setLoadingResults(true);
    setError('');
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/lecturer/exam-scores/${courseId}/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setResults(data.results || []);
      } else {
        const errorData = await response.json().catch(() => null);
        throw new Error(errorData?.error || 'Failed to fetch results');
      }
    } catch (err) {
      console.error('Error fetching results:', err);
      setError('Could not load results.');
      setResults([]);
    } finally {
      setLoadingResults(false);
    }
  };

  const handleCourseChange = (e) => {
    const courseId = e.target.value;
    setSelectedCourse(courseId);
    if (courseId) {
      fetchResults(courseId);
    } else {
      setResults([]);
    }
  };

  const handleEdit = (result) => {
    setEditingResult(result.id);
    setEditForm({
      ca_score: result.ca_score || '',
      exam_score: result.exam_score || ''
    });
  };

  const handleSave = async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/lecturer/exam-scores/${selectedCourse}/`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          student_id: editingResult,
          ca_score: parseFloat(editForm.ca_score) || null,
          exam_score: parseFloat(editForm.exam_score) || null,
        }),
      });

      if (response.ok) {
        // Refresh results
        fetchResults(selectedCourse);
        setEditingResult(null);
        setEditForm({ ca_score: '', exam_score: '' });
      } else {
        const errorData = await response.json().catch(() => null);
        throw new Error(errorData?.error || 'Failed to save scores');
      }
    } catch (err) {
      console.error('Error saving scores:', err);
      setError('Could not save scores.');
    }
  };

  const handleCancel = () => {
    setEditingResult(null);
    setEditForm({ ca_score: '', exam_score: '' });
  };

  const resultsColumns = [
    { key: 'student.name', label: 'Student Name' },
    { key: 'student.matric_number', label: 'Matric Number' },
    { key: 'ca_score', label: 'CA Score' },
    { key: 'exam_score', label: 'Exam Score' },
    { key: 'total_score', label: 'Total Score' },
    { key: 'grade', label: 'Grade' },
    { key: 'status', label: 'Status' },
    { key: 'actions', label: 'Actions' },
  ];

  const renderCell = (key, item) => {
    if (key === 'student.name') {
      return item.student.name;
    }
    if (key === 'student.matric_number') {
      return item.student.matric_number;
    }
    if (key === 'actions') {
      return (
        <button
          className="btn btn-sm btn-primary"
          onClick={() => handleEdit(item)}
          disabled={item.status !== 'draft'}
        >
          {item.status === 'draft' ? 'Edit' : 'View'}
        </button>
      );
    }
    return item[key];
  };

  return (
    <MainLayout>
      <div className="page-container">
        <h1>Exam Scores</h1>

        {error && <ErrorAlert message={error} />}

        <div className="form-group">
          <label htmlFor="courseSelect">Select Course:</label>
          <select
            id="courseSelect"
            value={selectedCourse}
            onChange={handleCourseChange}
            disabled={loadingCourses}
          >
            <option value="">Choose a course...</option>
            {courses.map(course => (
              <option key={course.id} value={course.id}>
                {course.code} - {course.title}
              </option>
            ))}
          </select>
        </div>

        {selectedCourse && (
          <div className="scores-section">
            <h2>Enter/Edit Scores</h2>

            {loadingResults ? (
              <LoadingSpinner />
            ) : (
              <>
                <DataTable
                  data={results}
                  columns={resultsColumns}
                  renderCell={renderCell}
                  emptyMessage="No results found for this course"
                />

                {editingResult && (
                  <div className="edit-form">
                    <h3>Edit Scores</h3>
                    <div className="form-row">
                      <div className="form-group">
                        <label htmlFor="caScore">CA Score:</label>
                        <input
                          type="number"
                          id="caScore"
                          value={editForm.ca_score}
                          onChange={(e) => setEditForm({...editForm, ca_score: e.target.value})}
                          min="0"
                          max="100"
                          step="0.01"
                        />
                      </div>
                      <div className="form-group">
                        <label htmlFor="examScore">Exam Score:</label>
                        <input
                          type="number"
                          id="examScore"
                          value={editForm.exam_score}
                          onChange={(e) => setEditForm({...editForm, exam_score: e.target.value})}
                          min="0"
                          max="100"
                          step="0.01"
                        />
                      </div>
                    </div>
                    <div className="form-actions">
                      <button className="btn btn-primary" onClick={handleSave}>
                        Save
                      </button>
                      <button className="btn btn-secondary" onClick={handleCancel}>
                        Cancel
                      </button>
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        )}
      </div>
    </MainLayout>
  );
};

export default ScoresPage;
