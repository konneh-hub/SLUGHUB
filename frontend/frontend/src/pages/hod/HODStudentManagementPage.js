/**
 * HOD Student Management Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const HODStudentManagementPage = () => {
  const [studentData, setStudentData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchStudents = async () => {
      try {
        const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/hod/students/`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          },
        });

        if (response.ok) {
          const data = await response.json();
          setStudentData(data);
        } else {
          throw new Error('Failed to fetch students');
        }
      } catch (err) {
        console.error('Error fetching students:', err);
        setError('Could not load students.');
      } finally {
        setLoading(false);
      }
    };

    fetchStudents();
  }, []);

  if (loading) return <MainLayout><LoadingSpinner /></MainLayout>;
  if (error) return <MainLayout><ErrorAlert message={error} /></MainLayout>;
  if (!studentData) return <MainLayout><ErrorAlert message="No student data available" /></MainLayout>;

  const { total_students, students } = studentData;

  const studentColumns = [
    { key: 'name', label: 'Name' },
    { key: 'matric_number', label: 'Matric Number' },
    { key: 'level', label: 'Level' },
    { key: 'cgpa', label: 'CGPA' },
    { key: 'enrollments', label: 'Enrollments' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <h1>Student Management</h1>

        {/* Department Students Summary */}
        <div className="card">
          <h3>Department Students Summary</h3>
          <div className="stat-item">
            <span className="stat-label">Total Students:</span>
            <span className="stat-value">{total_students}</span>
          </div>
        </div>

        {/* Enrollment Lists */}
        <div className="card">
          <h3>Department Students List</h3>
          <DataTable
            data={students}
            columns={studentColumns}
            emptyMessage="No students in department"
          />
        </div>
      </div>
    </MainLayout>
  );
};