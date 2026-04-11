/**
 * Dean Academic Oversight Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const DeanAcademicOversightPage = () => {
  const [oversightData, setOversightData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchOversightData = async () => {
      try {
        const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/dean/academic-oversight/`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          },
        });

        if (response.ok) {
          const data = await response.json();
          setOversightData(data);
        } else {
          const errorData = await response.json().catch(() => null);
          throw new Error(errorData?.error || 'Failed to fetch academic oversight data');
        }
      } catch (err) {
        console.error('Error fetching academic oversight data:', err);
        setError('Could not load academic oversight data.');
      } finally {
        setLoading(false);
      }
    };

    fetchOversightData();
  }, []);

  if (loading) return <MainLayout><LoadingSpinner /></MainLayout>;
  if (error) return <MainLayout><ErrorAlert message={error} /></MainLayout>;
  if (!oversightData) return <MainLayout><ErrorAlert message="No academic oversight data available" /></MainLayout>;

  const { course_allocations, teaching_loads } = oversightData;

  const allocationColumns = [
    { key: 'course__code', label: 'Course Code' },
    { key: 'course__title', label: 'Course Title' },
    { key: 'course__department', label: 'Department' },
    { key: 'lecturer__name', label: 'Lecturer' },
    { key: 'semester', label: 'Semester' },
    { key: 'course__credit_units', label: 'Credit Units' },
    { key: 'allocated_date', label: 'Allocated Date' },
  ];

  const teachingLoadColumns = [
    { key: 'lecturer__name', label: 'Lecturer' },
    { key: 'total_courses', label: 'Total Courses' },
    { key: 'total_credit_units', label: 'Total Credit Units' },
    { key: 'courses', label: 'Courses' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <h1>Academic Oversight</h1>

        {/* Course Allocation Review */}
        <div className="card">
          <h3>Course Allocation Review</h3>
          <DataTable
            data={course_allocations}
            columns={allocationColumns}
            emptyMessage="No course allocations available"
          />
        </div>

        {/* Teaching Load Analysis */}
        <div className="card">
          <h3>Teaching Load Analysis</h3>
          <DataTable
            data={teaching_loads}
            columns={teachingLoadColumns}
            emptyMessage="No teaching load data available"
          />
        </div>
      </div>
    </MainLayout>
  );
};
};