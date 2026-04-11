/**
 * Exam Officer Results Processing Page
 */

import React, { useState } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const ExamOfficerResultsProcessingPage = () => {
  const { data, loading, error } = useFetch('/course-results/');
  const [selectedSemester, setSelectedSemester] = useState('');
  const [selectedCourse, setSelectedCourse] = useState('');

  const results = data?.results || [];

  // Filter results based on selections
  const filteredResults = results.filter(result => {
    if (selectedSemester && result.semester_name !== selectedSemester) return false;
    if (selectedCourse && result.course_code !== selectedCourse) return false;
    return true;
  });

  // Get unique semesters and courses for filters
  const semesters = [...new Set(results.map(r => r.semester_name))];
  const courses = [...new Set(results.map(r => `${r.course_code} - ${r.course_title}`))];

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

  const statusSummary = results.reduce((acc, result) => {
    acc[result.status] = (acc[result.status] || 0) + 1;
    return acc;
  }, {});

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Results Processing</h1>
          <p>Monitor and validate result processing across courses and semesters</p>
        </div>

        {error && <ErrorAlert message={error} />}

        <div className="filters-section">
          <div className="filter-group">
            <label>Semester:</label>
            <select
              value={selectedSemester}
              onChange={(e) => setSelectedSemester(e.target.value)}
            >
              <option value="">All Semesters</option>
              {semesters.map(semester => (
                <option key={semester} value={semester}>{semester}</option>
              ))}
            </select>
          </div>

          <div className="filter-group">
            <label>Course:</label>
            <select
              value={selectedCourse}
              onChange={(e) => setSelectedCourse(e.target.value)}
            >
              <option value="">All Courses</option>
              {courses.map(course => (
                <option key={course} value={course.split(' - ')[0]}>{course}</option>
              ))}
            </select>
          </div>
        </div>

        <div className="summary-cards">
          <div className="summary-card">
            <h3>Total Results</h3>
            <p className="summary-value">{filteredResults.length}</p>
          </div>

          {Object.entries(statusSummary).map(([status, count]) => (
            <div key={status} className="summary-card">
              <h3>{status.replace('_', ' ').toUpperCase()}</h3>
              <p className="summary-value">{count}</p>
            </div>
          ))}
        </div>

        {loading ? (
          <LoadingSpinner />
        ) : (
          <DataTable
            data={filteredResults}
            columns={columns}
            emptyMessage="No results found for the selected filters"
          />
        )}
      </div>
    </MainLayout>
  );
};

export default ExamOfficerResultsProcessingPage;