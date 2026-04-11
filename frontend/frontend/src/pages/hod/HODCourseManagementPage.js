/**
 * HOD Course Management Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const HODCourseManagementPage = () => {
  const [courses, setCourses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({ code: '', title: '', credit_units: '' });

  useEffect(() => {
    fetchCourses();
  }, []);

  const fetchCourses = async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/hod/courses/`, {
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

  const handleAddCourse = async (e) => {
    e.preventDefault();
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/hod/courses/`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(formData),
      });

      if (response.ok) {
        setFormData({ code: '', title: '', credit_units: '' });
        setShowForm(false);
        await fetchCourses();
      } else {
        throw new Error('Failed to create course');
      }
    } catch (err) {
      setError('Could not create course.');
    }
  };

  if (loading) return <MainLayout><LoadingSpinner /></MainLayout>;
  if (error) return <MainLayout><ErrorAlert message={error} /></MainLayout>;

  const courseColumns = [
    { key: 'code', label: 'Course Code' },
    { key: 'title', label: 'Course Title' },
    { key: 'credit_units', label: 'Credit Units' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Course Management</h1>
          <button className="btn btn-primary" onClick={() => setShowForm(!showForm)}>
            {showForm ? 'Cancel' : 'Add New Course'}
          </button>
        </div>

        {showForm && (
          <div className="card">
            <h3>Add New Course</h3>
            <form onSubmit={handleAddCourse}>
              <div className="form-group">
                <label htmlFor="code">Course Code:</label>
                <input
                  type="text"
                  id="code"
                  value={formData.code}
                  onChange={(e) => setFormData({ ...formData, code: e.target.value })}
                  required
                />
              </div>
              <div className="form-group">
                <label htmlFor="title">Course Title:</label>
                <input
                  type="text"
                  id="title"
                  value={formData.title}
                  onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                  required
                />
              </div>
              <div className="form-group">
                <label htmlFor="credit_units">Credit Units:</label>
                <input
                  type="number"
                  id="credit_units"
                  value={formData.credit_units}
                  onChange={(e) => setFormData({ ...formData, credit_units: e.target.value })}
                  required
                  min="1"
                />
              </div>
              <button type="submit" className="btn btn-success">Create Course</button>
            </form>
          </div>
        )}

        {/* Courses List */}
        <div className="card">
          <h3>Courses List</h3>
          <DataTable
            data={courses}
            columns={courseColumns}
            emptyMessage="No courses available"
          />
        </div>
      </div>
    </MainLayout>
  );
};