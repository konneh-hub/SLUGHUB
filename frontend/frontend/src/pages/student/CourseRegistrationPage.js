/**
 * Course Registration Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable, SuccessAlert } from '../../components';
import '../../styles/pages.css';

export const CourseRegistrationPage = () => {
  const [availableCourses, setAvailableCourses] = useState([]);
  const [registeredCourses, setRegisteredCourses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [selectedSemester, setSelectedSemester] = useState('');

  useEffect(() => {
    fetchRegistrationData();
  }, []);

  const fetchRegistrationData = async () => {
    try {
      const [coursesResponse, registeredResponse] = await Promise.all([
        fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/student/available-courses/`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          },
        }),
        fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/student/registered-courses/`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          },
        })
      ]);

      if (coursesResponse.ok && registeredResponse.ok) {
        const coursesData = await coursesResponse.json();
        const registeredData = await registeredResponse.json();
        setAvailableCourses(coursesData);
        setRegisteredCourses(registeredData);
      } else {
        throw new Error('Failed to fetch registration data');
      }
    } catch (err) {
      console.error('Error fetching registration data:', err);
      setError('Could not load course registration data.');
    } finally {
      setLoading(false);
    }
  };

  const handleRegisterCourse = async (courseId) => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/student/register-course/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
        body: JSON.stringify({ course_id: courseId, semester: selectedSemester }),
      });

      if (response.ok) {
        setSuccess('Course registered successfully!');
        fetchRegistrationData(); // Refresh data
      } else {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to register course');
      }
    } catch (err) {
      console.error('Error registering course:', err);
      setError('Failed to register course.');
    }
  };

  const handleDropCourse = async (registrationId) => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/student/drop-course/${registrationId}/`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        setSuccess('Course dropped successfully!');
        fetchRegistrationData(); // Refresh data
      } else {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to drop course');
      }
    } catch (err) {
      console.error('Error dropping course:', err);
      setError('Failed to drop course.');
    }
  };

  if (loading) return (
    <MainLayout>
      <LoadingSpinner />
    </MainLayout>
  );

  const availableColumns = [
    { key: 'code', label: 'Course Code' },
    { key: 'title', label: 'Course Title' },
    { key: 'credit_units', label: 'Credits' },
    { key: 'department', label: 'Department' },
    { key: 'lecturer', label: 'Lecturer' },
  ];

  const registeredColumns = [
    { key: 'code', label: 'Course Code' },
    { key: 'title', label: 'Course Title' },
    { key: 'credit_units', label: 'Credits' },
    { key: 'status', label: 'Status' },
    { key: 'actions', label: 'Actions' },
  ];

  // Add actions to registered courses
  const registeredWithActions = registeredCourses.map(course => ({
    ...course,
    actions: course.status === 'approved' ? (
      <button
        className="btn btn-danger btn-sm"
        onClick={() => handleDropCourse(course.registration_id)}
      >
        Drop
      </button>
    ) : (
      <span className="text-muted">{course.status}</span>
    )
  }));

  // Add register button to available courses
  const availableWithActions = availableCourses.map(course => ({
    ...course,
    actions: (
      <button
        className="btn btn-primary btn-sm"
        onClick={() => handleRegisterCourse(course.id)}
      >
        Register
      </button>
    )
  }));

  return (
    <MainLayout>
      <div className="page-container">
        <h1>Course Registration</h1>

        {error && <ErrorAlert message={error} />}
        {success && <SuccessAlert message={success} />}

        {/* Semester Selection */}
        <div className="form-group mb-4">
          <label htmlFor="semester">Select Semester:</label>
          <select
            id="semester"
            className="form-control"
            value={selectedSemester}
            onChange={(e) => setSelectedSemester(e.target.value)}
          >
            <option value="">Select Semester</option>
            <option value="2024/2025 Semester 1">2024/2025 Semester 1</option>
            <option value="2024/2025 Semester 2">2024/2025 Semester 2</option>
          </select>
        </div>

        {/* Available Courses */}
        <div className="dashboard-section">
          <h2>Available Courses</h2>
          {availableWithActions.length > 0 ? (
            <DataTable
              columns={[...availableColumns, { key: 'actions', label: 'Actions' }]}
              data={availableWithActions}
              searchable={true}
            />
          ) : (
            <p>No courses available for registration.</p>
          )}
        </div>

        {/* Registered Courses */}
        <div className="dashboard-section">
          <h2>My Registered Courses</h2>
          {registeredWithActions.length > 0 ? (
            <DataTable
              columns={registeredColumns}
              data={registeredWithActions}
              searchable={true}
            />
          ) : (
            <p>No courses registered yet.</p>
          )}
        </div>
      </div>
    </MainLayout>
  );
};

export default CourseRegistrationPage;