/**
 * Student Attendance Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const AttendancePage = () => {
  const [attendanceData, setAttendanceData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedCourse, setSelectedCourse] = useState('');

  useEffect(() => {
    fetchAttendance();
  }, []);

  const fetchAttendance = async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/student/attendance/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setAttendanceData(data);
      } else {
        const errorData = await response.json().catch(() => null);
        throw new Error(errorData?.error || 'Failed to fetch attendance data');
      }
    } catch (err) {
      console.error('Error fetching attendance:', err);
      setError('Could not load attendance records.');
    } finally {
      setLoading(false);
    }
  };

  if (loading) return (
    <MainLayout>
      <LoadingSpinner />
    </MainLayout>
  );

  if (error) return (
    <MainLayout>
      <ErrorAlert message={error} />
    </MainLayout>
  );

  if (!attendanceData) return (
    <MainLayout>
      <ErrorAlert message="No attendance data available" />
    </MainLayout>
  );

  const { courses, overall_stats } = attendanceData;

  const attendanceColumns = [
    { key: 'date', label: 'Date' },
    { key: 'course', label: 'Course' },
    { key: 'status', label: 'Status' },
    { key: 'lecturer', label: 'Lecturer' },
  ];

  const courseStatsColumns = [
    { key: 'course_code', label: 'Course Code' },
    { key: 'course_title', label: 'Course Title' },
    { key: 'total_classes', label: 'Total Classes' },
    { key: 'present', label: 'Present' },
    { key: 'absent', label: 'Absent' },
    { key: 'percentage', label: 'Attendance %' },
  ];

  // Filter attendance records by selected course
  const filteredAttendance = selectedCourse
    ? attendanceData.attendance_records.filter(record => record.course_code === selectedCourse)
    : attendanceData.attendance_records;

  return (
    <MainLayout>
      <div className="page-container">
        <h1>My Attendance</h1>

        {/* Overall Statistics */}
        <div className="stats-grid mb-4">
          <div className="info-card">
            <h3>Overall Attendance</h3>
            <p className="large-text">{overall_stats?.overall_percentage || 0}%</p>
          </div>
          <div className="info-card">
            <h3>Total Classes</h3>
            <p className="large-text">{overall_stats?.total_classes || 0}</p>
          </div>
          <div className="info-card">
            <h3>Present</h3>
            <p className="large-text">{overall_stats?.total_present || 0}</p>
          </div>
          <div className="info-card">
            <h3>Absent</h3>
            <p className="large-text">{overall_stats?.total_absent || 0}</p>
          </div>
        </div>

        {/* Course-wise Statistics */}
        <div className="dashboard-section">
          <h2>Course-wise Attendance</h2>
          {courses && courses.length > 0 ? (
            <DataTable
              columns={courseStatsColumns}
              data={courses}
              searchable={true}
            />
          ) : (
            <p>No course attendance data available.</p>
          )}
        </div>

        {/* Attendance Records */}
        <div className="dashboard-section">
          <div className="d-flex justify-content-between align-items-center mb-3">
            <h2>Attendance Records</h2>
            <div className="form-group mb-0">
              <select
                className="form-control"
                value={selectedCourse}
                onChange={(e) => setSelectedCourse(e.target.value)}
              >
                <option value="">All Courses</option>
                {courses && courses.map(course => (
                  <option key={course.course_code} value={course.course_code}>
                    {course.course_code} - {course.course_title}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {filteredAttendance && filteredAttendance.length > 0 ? (
            <DataTable
              columns={attendanceColumns}
              data={filteredAttendance}
              searchable={true}
            />
          ) : (
            <p>No attendance records found.</p>
          )}
        </div>
      </div>
    </MainLayout>
  );
};

export default AttendancePage;