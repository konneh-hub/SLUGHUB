/**
 * HOD Lecturer Management Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const HODLecturerManagementPage = () => {
  const [lecturers, setLecturers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchLecturers = async () => {
      try {
        const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/hod/lecturers/`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          },
        });

        if (response.ok) {
          const data = await response.json();
          setLecturers(data);
        } else {
          throw new Error('Failed to fetch lecturers');
        }
      } catch (err) {
        console.error('Error fetching lecturers:', err);
        setError('Could not load lecturers.');
      } finally {
        setLoading(false);
      }
    };

    fetchLecturers();
  }, []);

  if (loading) return <MainLayout><LoadingSpinner /></MainLayout>;
  if (error) return <MainLayout><ErrorAlert message={error} /></MainLayout>;

  const lecturerColumns = [
    { key: 'name', label: 'Name' },
    { key: 'email', label: 'Email' },
    { key: 'employee_id', label: 'Employee ID' },
    { key: 'courses_assigned', label: 'Courses Assigned' },
    { key: 'total_credit_units', label: 'Total Credit Units' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <h1>Lecturer Management</h1>

        {/* Lecturer List */}
        <div className="card">
          <h3>Lecturers List</h3>
          <DataTable
            data={lecturers}
            columns={lecturerColumns}
            emptyMessage="No lecturers available"
          />
        </div>

        {/* Workload Summary */}
        <div className="card">
          <h3>Workload Summary</h3>
          <div className="stats-grid">
            <div className="stat-item">
              <span className="stat-label">Total Lecturers:</span>
              <span className="stat-value">{lecturers.length}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Average Credit Units:</span>
              <span className="stat-value">
                {lecturers.length > 0
                  ? (lecturers.reduce((sum, l) => sum + l.total_credit_units, 0) / lecturers.length).toFixed(1)
                  : 0}
              </span>
            </div>
          </div>
        </div>
      </div>
    </MainLayout>
  );
};