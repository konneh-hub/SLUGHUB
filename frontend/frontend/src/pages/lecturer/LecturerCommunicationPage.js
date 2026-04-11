/**
 * Lecturer Communication Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const LecturerCommunicationPage = () => {
  const [announcements, setAnnouncements] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({
    title: '',
    message: '',
    type: 'announcement',
    course_id: ''
  });

  useEffect(() => {
    fetchAnnouncements();
  }, []);

  const fetchAnnouncements = async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/lecturer/communication/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setAnnouncements(data.announcements || []);
      } else {
        throw new Error('Failed to fetch announcements');
      }
    } catch (err) {
      console.error('Error fetching announcements:', err);
      setError('Could not load announcements.');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!formData.title || !formData.message) {
      setError('Please provide title and message');
      return;
    }

    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/lecturer/communication/`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(formData),
      });

      if (response.ok) {
        const data = await response.json();
        setFormData({
          title: '',
          message: '',
          type: 'announcement',
          course_id: ''
        });
        setShowForm(false);
        fetchAnnouncements(); // Refresh list
        setError('');
      } else {
        const errorData = await response.json().catch(() => null);
        throw new Error(errorData?.error || 'Failed to send announcement');
      }
    } catch (err) {
      console.error('Error sending announcement:', err);
      setError('Could not send announcement.');
    }
  };

  const announcementsColumns = [
    { key: 'title', label: 'Title' },
    { key: 'message', label: 'Message' },
    { key: 'created_at', label: 'Date Sent' },
    { key: 'recipient_count', label: 'Recipients' },
  ];

  const renderCell = (key, item) => {
    if (key === 'created_at') {
      return new Date(item.created_at).toLocaleDateString();
    }
    if (key === 'message') {
      return item.message.length > 50 ? `${item.message.substring(0, 50)}...` : item.message;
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
        <h1>Communication</h1>

        {error && <ErrorAlert message={error} />}

        <div className="communication-controls">
          <button
            className="btn btn-primary"
            onClick={() => setShowForm(!showForm)}
          >
            {showForm ? 'Cancel' : 'Send Announcement'}
          </button>
        </div>

        {showForm && (
          <div className="announcement-form">
            <h3>Send Announcement</h3>
            <form onSubmit={handleSubmit}>
              <div className="form-group">
                <label htmlFor="announcementType">Type:</label>
                <select
                  id="announcementType"
                  value={formData.type}
                  onChange={(e) => setFormData({...formData, type: e.target.value})}
                >
                  <option value="announcement">Announcement</option>
                  <option value="message">Message</option>
                </select>
              </div>
              <div className="form-group">
                <label htmlFor="announcementTitle">Title:</label>
                <input
                  type="text"
                  id="announcementTitle"
                  value={formData.title}
                  onChange={(e) => setFormData({...formData, title: e.target.value})}
                  placeholder="Enter announcement title"
                  required
                />
              </div>
              <div className="form-group">
                <label htmlFor="announcementMessage">Message:</label>
                <textarea
                  id="announcementMessage"
                  value={formData.message}
                  onChange={(e) => setFormData({...formData, message: e.target.value})}
                  placeholder="Enter your message"
                  rows="5"
                  required
                />
              </div>
              <div className="form-group">
                <label htmlFor="courseId">Course (optional - leave empty for all students):</label>
                <input
                  type="text"
                  id="courseId"
                  value={formData.course_id}
                  onChange={(e) => setFormData({...formData, course_id: e.target.value})}
                  placeholder="Enter course ID for course-specific announcement"
                />
              </div>
              <div className="form-actions">
                <button type="submit" className="btn btn-primary">
                  Send
                </button>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setShowForm(false)}
                >
                  Cancel
                </button>
              </div>
            </form>
          </div>
        )}

        <div className="announcements-section">
          <h3>Sent Announcements</h3>
          <DataTable
            data={announcements}
            columns={announcementsColumns}
            renderCell={renderCell}
            emptyMessage="No announcements sent yet"
          />
        </div>
      </div>
    </MainLayout>
  );
};