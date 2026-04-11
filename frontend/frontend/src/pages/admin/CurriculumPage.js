/**
 * Curriculum Page - University Admin
 * Manages courses and curriculum
 */

import React from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const CurriculumPage = () => {
  const { data: courses, loading, error } = useFetch('/courses/');

  const courseColumns = [
    { key: 'code', header: 'Course Code' },
    { key: 'title', header: 'Course Title' },
    { key: 'department', header: 'Department' },
    { key: 'faculty', header: 'Faculty' },
    { key: 'university', header: 'University' },
    { key: 'credit_units', header: 'Credit Units' },
    { key: 'level', header: 'Level' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Curriculum Management</h1>
        </div>

        <div className="data-section">
          <h2>Courses</h2>
          {error && <ErrorAlert message={error} />}
          {loading ? (
            <LoadingSpinner />
          ) : (
            <DataTable
              data={courses?.results || []}
              columns={courseColumns}
              emptyMessage="No courses found"
            />
          )}
        </div>
      </div>
    </MainLayout>
  );
};

export default CurriculumPage;