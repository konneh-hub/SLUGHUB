/**
 * Lecturer Class Management Page
 */

import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const LecturerClassManagementPage = () => {
  const { courseId } = useParams();
  const [courseData, setCourseData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchClassData = async () => {
      if (!courseId) {
        // Fetch all courses with student counts
        try {
          const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/lecturer/class-management/`, {
            headers: {
              'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
            },
          });

          if (response.ok) {
            const data = await response.json();
            setCourseData({ courses: data });
          } else {
            throw new Error('Failed to fetch courses');
          }
        } catch (err) {
          console.error('Error fetching courses:', err);
          setError('Could not load courses.');
        } finally {
          setLoading(false);
        }
      } else {
        // Fetch specific course details
        try {
          const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/lecturer/class-management/${courseId}/`, {
            headers: {
              'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
            },
          });

          if (response.ok) {
            const data = await response.json();
            setCourseData(data);
          } else {
            const errorData = await response.json().catch(() => null);
            throw new Error(errorData?.error || 'Failed to fetch course details');
          }
        } catch (err) {
          console.error('Error fetching course details:', err);
          setError('Could not load course details.');
        } finally {
          setLoading(false);
        }
      }
    };

    fetchClassData();
  }, [courseId]);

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

  if (!courseData) return (
    <MainLayout>
      <ErrorAlert message="No data available" />
    </MainLayout>
  );

  // If no courseId, show course list
  if (!courseId) {
    const coursesColumns = [
      { key: 'code', label: 'Course Code' },
      { key: 'title', label: 'Course Title' },
      { key: 'student_count', label: 'Students' },
      { key: 'actions', label: 'Actions' },
    ];

    const renderCell = (key, item) => {
      if (key === 'actions') {
        return (
          <a
            href={`/lecturer/class-management/${item.id}`}
            className="btn btn-sm btn-primary"
          >
            View Students
          </a>
        );
      }
      return item[key];
    };

    return (
      <MainLayout>
        <div className="page-container">
          <h1>Class Management</h1>
          <p>Select a course to view student list and manage attendance.</p>

          <DataTable
            data={courseData.courses}
            columns={coursesColumns}
            renderCell={renderCell}
            emptyMessage="No courses assigned"
          />
        </div>
      </MainLayout>
    );
  }

  // Show specific course student list
  const studentsColumns = [
    { key: 'name', label: 'Student Name' },
    { key: 'matric_number', label: 'Matric Number' },
    { key: 'email', label: 'Email' },
    { key: 'level', label: 'Level' },
    { key: 'registration_date', label: 'Registration Date' },
    { key: 'actions', label: 'Actions' },
  ];

  const renderCell = (key, item) => {
    if (key === 'registration_date') {
      return new Date(item.registration_date).toLocaleDateString();
    }
    if (key === 'actions') {
      return (
        <div className="action-buttons">
          <button className="btn btn-sm btn-secondary">
            View Profile
          </button>
          <button className="btn btn-sm btn-warning">
            Mark Attendance
          </button>
        </div>
      );
    }
    return item[key];
  };

  return (
    <MainLayout>
      <div className="page-container">
        <h1>Class Management</h1>

        <div className="course-header">
          <h2>{courseData.course.code} - {courseData.course.title}</h2>
          <p>Total Students: {courseData.total_students}</p>
        </div>

        <div className="students-section">
          <h3>Student List</h3>
          <DataTable
            data={courseData.students}
            columns={studentsColumns}
            renderCell={renderCell}
            emptyMessage="No students registered for this course"
          />
        </div>

        <div className="attendance-section">
          <h3>Attendance Tracking</h3>
          <p>Attendance management features will be implemented here.</p>
          <div className="placeholder-actions">
            <button className="btn btn-primary">Take Attendance</button>
            <button className="btn btn-secondary">View Attendance Reports</button>
          </div>
        </div>
      </div>
    </MainLayout>
  );
};