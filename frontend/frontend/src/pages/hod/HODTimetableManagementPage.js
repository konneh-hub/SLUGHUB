/**
 * HOD Timetable Management Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const HODTimetableManagementPage = () => {
  const [timetableData, setTimetableData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [timetableType, setTimetableType] = useState('class');

  useEffect(() => {
    const fetchTimetable = async () => {
      try {
        const response = await fetch(
          `${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/hod/timetable/?type=${timetableType}`,
          {
            headers: {
              'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
            },
          }
        );

        if (response.ok) {
          const data = await response.json();
          setTimetableData(data);
        } else {
          throw new Error('Failed to fetch timetable');
        }
      } catch (err) {
        console.error('Error fetching timetable:', err);
        setError('Could not load timetable.');
      } finally {
        setLoading(false);
      }
    };

    fetchTimetable();
  }, [timetableType]);

  if (loading) return <MainLayout><LoadingSpinner /></MainLayout>;
  if (error) return <MainLayout><ErrorAlert message={error} /></MainLayout>;
  if (!timetableData) return <MainLayout><ErrorAlert message="No timetable data available" /></MainLayout>;

  const { timetable } = timetableData;

  const timetableColumns = [
    { key: 'course', label: 'Course Code' },
    { key: 'course_title', label: 'Course Title' },
    { key: 'lecturer', label: 'Lecturer' },
    { key: 'semester', label: 'Semester' },
    { key: 'allocated_date', label: 'Allocated Date' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <h1>Timetable Management</h1>

        {/* Timetable Type Selector */}
        <div className="card">
          <h3>Select Timetable Type</h3>
          <div className="form-group">
            <label htmlFor="timetableType">Timetable Type:</label>
            <select
              id="timetableType"
              value={timetableType}
              onChange={(e) => setTimetableType(e.target.value)}
            >
              <option value="class">Class Schedule</option>
              <option value="exam">Exam Timetable</option>
            </select>
          </div>
        </div>

        {/* Class Schedule / Exam Timetable */}
        <div className="card">
          <h3>{timetableType === 'class' ? 'Class Schedule' : 'Exam Timetable'}</h3>
          <DataTable
            data={timetable}
            columns={timetableColumns}
            emptyMessage={`No ${timetableType === 'class' ? 'class' : 'exam'} timetable available`}
          />
        </div>
      </div>
    </MainLayout>
  );
};