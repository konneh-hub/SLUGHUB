/**
 * My Courses Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const MyCoursesPage = () => {
  const [courses, setCourses] = useState([]);
  const [selectedCourse, setSelectedCourse] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchMyCourses();
  }, []);

  const fetchMyCourses = async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/student/my-courses/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setCourses(data);
      } else {
        const errorData = await response.json().catch(() => null);
        throw new Error(errorData?.error || 'Failed to fetch courses');
      }
    } catch (err) {
      console.error('Error fetching courses:', err);
      setError('Could not load your courses.');
    } finally {
      setLoading(false);
    }
  };

  const handleViewCourse = (course) => {
    setSelectedCourse(course);
  };

  const handleBackToList = () => {
    setSelectedCourse(null);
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

  const coursesColumns = [
    { key: 'code', label: 'Course Code' },
    { key: 'title', label: 'Course Title' },
    { key: 'credit_units', label: 'Credits' },
    { key: 'lecturer', label: 'Lecturer' },
    { key: 'semester', label: 'Semester' },
    { key: 'actions', label: 'Actions' },
  ];

  // Add actions to courses
  const coursesWithActions = courses.map(course => ({
    ...course,
    actions: (
      <button
        className="btn btn-primary btn-sm"
        onClick={() => handleViewCourse(course)}
      >
        View Details
      </button>
    )
  }));

  if (selectedCourse) {
    return (
      <MainLayout>
        <div className="page-container">
          <div className="d-flex justify-content-between align-items-center mb-4">
            <h1>{selectedCourse.title}</h1>
            <button
              className="btn btn-secondary"
              onClick={handleBackToList}
            >
              Back to Courses
            </button>
          </div>

          <div className="row">
            <div className="col-md-8">
              <div className="card">
                <div className="card-header">
                  <h3>Course Information</h3>
                </div>
                <div className="card-body">
                  <p><strong>Code:</strong> {selectedCourse.code}</p>
                  <p><strong>Title:</strong> {selectedCourse.title}</p>
                  <p><strong>Credits:</strong> {selectedCourse.credit_units}</p>
                  <p><strong>Department:</strong> {selectedCourse.department}</p>
                  <p><strong>Lecturer:</strong> {selectedCourse.lecturer}</p>
                  <p><strong>Semester:</strong> {selectedCourse.semester}</p>
                  <p><strong>Description:</strong> {selectedCourse.description || 'No description available.'}</p>
                </div>
              </div>
            </div>

            <div className="col-md-4">
              <div className="card">
                <div className="card-header">
                  <h3>Course Materials</h3>
                </div>
                <div className="card-body">
                  {selectedCourse.materials && selectedCourse.materials.length > 0 ? (
                    <ul className="list-group">
                      {selectedCourse.materials.map((material, index) => (
                        <li key={index} className="list-group-item">
                          <a href={material.url} target="_blank" rel="noopener noreferrer">
                            {material.title}
                          </a>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p>No materials available yet.</p>
                  )}
                </div>
              </div>

              <div className="card mt-3">
                <div className="card-header">
                  <h3>Lecturer Contact</h3>
                </div>
                <div className="card-body">
                  <p><strong>Name:</strong> {selectedCourse.lecturer}</p>
                  <p><strong>Email:</strong> {selectedCourse.lecturer_email || 'Not available'}</p>
                  <p><strong>Office:</strong> {selectedCourse.office_location || 'Not available'}</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </MainLayout>
    );
  }

  return (
    <MainLayout>
      <div className="page-container">
        <h1>My Courses</h1>

        {coursesWithActions.length > 0 ? (
          <DataTable
            columns={coursesColumns}
            data={coursesWithActions}
            searchable={true}
          />
        ) : (
          <div className="text-center mt-5">
            <p>You are not registered for any courses yet.</p>
            <a href="/student/course-registration" className="btn btn-primary">
              Register for Courses
            </a>
          </div>
        )}
      </div>
    </MainLayout>
  );
};

export default MyCoursesPage;