/**
 * Lecturer Dashboard
 */

import React from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert } from '../../components';
import '../../styles/pages.css';

export const LecturerDashboard = () => {
  const { data: results, loading, error } = useFetch('/course-results/');

  return (
    <MainLayout>
      <div className="dashboard">
        <h1>Lecturer Dashboard</h1>
        
        {error && <ErrorAlert message={error} />}
        {loading ? (
          <LoadingSpinner />
        ) : (
          <div className="results-table">
            <h2>Your Courses</h2>
            <table>
              <thead>
                <tr>
                  <th>Course Code</th>
                  <th>Course Title</th>
                  <th>Student</th>
                  <th>Status</th>
                  <th>Grade</th>
                </tr>
              </thead>
              <tbody>
                {results?.results && results.results.length > 0 ? (
                  results.results.map(result => (
                    <tr key={result.id}>
                      <td>{result.course_code}</td>
                      <td>{result.course_title}</td>
                      <td>{result.student_name}</td>
                      <td>{result.status}</td>
                      <td>{result.grade || 'N/A'}</td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan="5">No results found</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </MainLayout>
  );
};

export default LecturerDashboard;
