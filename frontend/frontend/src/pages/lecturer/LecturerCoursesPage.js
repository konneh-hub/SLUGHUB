/**
 * Lecturer My Courses Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const LecturerCoursesPage = () => {
  const [courses, setCourses] = useState([]);
  const [selectedCourse, setSelectedCourse] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchCourses = async () => {
      try {
        const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/lecturer/courses/`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          },
        });

        if (response.ok) {
          const data = await response.json();
          setCourses(data);
        } else {
          throw new Error('Failed to fetch courses');
        }
      } catch (err) {
        console.error('Error fetching courses:', err);
        setError('Could not load courses.');
      } finally {
        setLoading(false);
      }
    };

    fetchCourses();
  }, []);

  const coursesColumns = [
    { key: 'code', label: 'Course Code' },
    { key: 'title', label: 'Course Title' },
    { key: 'credit_units', label: 'Credits' },
    { key: 'department', label: 'Department' },
    { key: 'semester', label: 'Semester' },
    { key: 'actions', label: 'Actions' },
  ];

  const renderCell = (key, item) => {
    if (key === 'actions') {
      return (
        <div className="action-buttons">
          <button
            className="btn btn-sm btn-primary"
            onClick={() => setSelectedCourse(item)}
          >
            View Details
          </button>
          <a
            href={`/lecturer/class-management/${item.id}`}
            className="btn btn-sm btn-secondary"
          >
            Class Management
          </a>
          <a
            href={`/lecturer/assessments/${item.id}`}
            className="btn btn-sm btn-secondary"
          >
            Assessments
          </a>
        </div>
      );
    }
    return item[key];
  };

  if (loading) return (
    <MainLayout>
      <LoadingSpinner />
    </MainLayout>
  );

  return (
    <MainLayout>
      <div className="page-container">
        <h1>My Courses</h1>

        {error && <ErrorAlert message={error} />}

        <div className="courses-section">
          <DataTable
            data={courses}
            columns={coursesColumns}
            renderCell={renderCell}
            emptyMessage="No courses assigned"
          />
        </div>

        {selectedCourse && (
          <div className="course-details-modal">
            <div className="modal-content">
              <h2>Course Details</h2>
              <div className="course-info">
                <div className="info-row">
                  <span className="label">Code:</span>
                  <span className="value">{selectedCourse.code}</span>
                </div>
                <div className="info-row">
                  <span className="label">Title:</span>
                  <span className="value">{selectedCourse.title}</span>
                </div>
                <div className="info-row">
                  <span className="label">Credits:</span>
                  <span className="value">{selectedCourse.credit_units}</span>
                </div>
                <div className="info-row">
                  <span className="label">Department:</span>
                  <span className="value">{selectedCourse.department}</span>
                </div>
                <div className="info-row">
                  <span className="label">Semester:</span>
                  <span className="value">{selectedCourse.semester}</span>
                </div>
                <div className="info-row">
                  <span className="label">Allocated Date:</span>
                  <span className="value">{new Date(selectedCourse.allocated_date).toLocaleDateString()}</span>
                </div>
              </div>

              <div className="course-materials">
                <h3>Course Materials</h3>
                {selectedCourse.materials && selectedCourse.materials.length > 0 ? (
                  <ul>
                    {selectedCourse.materials.map((material, index) => (
                      <li key={index}>
                        <a href={material.url} target="_blank" rel="noopener noreferrer">
                          {material.title}
                        </a>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p>No materials uploaded yet.</p>
                )}
              </div>

              <div className="modal-actions">
                <button
                  className="btn btn-secondary"
                  onClick={() => setSelectedCourse(null)}
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </MainLayout>
  );
};