/**
 * Student Communication Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, SuccessAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const CommunicationPage = () => {
  const [announcements, setAnnouncements] = useState([]);
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [activeTab, setActiveTab] = useState('announcements');
  const [newMessage, setNewMessage] = useState({
    recipient: '',
    subject: '',
    message: ''
  });

  useEffect(() => {
    fetchCommunications();
  }, []);

  const fetchCommunications = async () => {
    try {
      const [announcementsResponse, messagesResponse] = await Promise.all([
        fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/student/announcements/`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          },
        }),
        fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/student/messages/`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          },
        })
      ]);

      if (announcementsResponse.ok && messagesResponse.ok) {
        const announcementsData = await announcementsResponse.json();
        const messagesData = await messagesResponse.json();
        setAnnouncements(announcementsData);
        setMessages(messagesData);
      } else {
        throw new Error('Failed to fetch communications');
      }
    } catch (err) {
      console.error('Error fetching communications:', err);
      setError('Could not load communications.');
    } finally {
      setLoading(false);
    }
  };

  const handleSendMessage = async () => {
    if (!newMessage.recipient || !newMessage.subject || !newMessage.message) {
      setError('Please fill in all fields.');
      return;
    }

    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/student/send-message/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
        body: JSON.stringify(newMessage),
      });

      if (response.ok) {
        setSuccess('Message sent successfully!');
        setNewMessage({ recipient: '', subject: '', message: '' });
        fetchCommunications(); // Refresh messages
      } else {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to send message');
      }
    } catch (err) {
      console.error('Error sending message:', err);
      setError('Failed to send message.');
    }
  };

  if (loading) return (
    <MainLayout>
      <LoadingSpinner />
    </MainLayout>
  );

  const announcementsColumns = [
    { key: 'title', label: 'Title' },
    { key: 'sender', label: 'From' },
    { key: 'created_at', label: 'Date' },
    { key: 'type', label: 'Type' },
  ];

  const messagesColumns = [
    { key: 'subject', label: 'Subject' },
    { key: 'recipient', label: 'To' },
    { key: 'created_at', label: 'Date' },
    { key: 'status', label: 'Status' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <h1>Communication</h1>

        {error && <ErrorAlert message={error} />}
        {success && <SuccessAlert message={success} />}

        {/* Tab Navigation */}
        <div className="tabs">
          <button
            className={`tab-button ${activeTab === 'announcements' ? 'active' : ''}`}
            onClick={() => setActiveTab('announcements')}
          >
            Announcements
          </button>
          <button
            className={`tab-button ${activeTab === 'messages' ? 'active' : ''}`}
            onClick={() => setActiveTab('messages')}
          >
            My Messages
          </button>
          <button
            className={`tab-button ${activeTab === 'compose' ? 'active' : ''}`}
            onClick={() => setActiveTab('compose')}
          >
            Compose Message
          </button>
        </div>

        {/* Tab Content */}
        <div className="tab-content">
          {activeTab === 'announcements' && (
            <div className="dashboard-section">
              <h2>Announcements</h2>
              {announcements && announcements.length > 0 ? (
                <DataTable
                  columns={announcementsColumns}
                  data={announcements}
                  searchable={true}
                />
              ) : (
                <p>No announcements available.</p>
              )}
            </div>
          )}

          {activeTab === 'messages' && (
            <div className="dashboard-section">
              <h2>My Messages</h2>
              {messages && messages.length > 0 ? (
                <DataTable
                  columns={messagesColumns}
                  data={messages}
                  searchable={true}
                />
              ) : (
                <p>No messages sent yet.</p>
              )}
            </div>
          )}

          {activeTab === 'compose' && (
            <div className="dashboard-section">
              <h2>Compose New Message</h2>
              <div className="card">
                <div className="card-body">
                  <div className="form-group">
                    <label htmlFor="recipient">Recipient</label>
                    <select
                      id="recipient"
                      className="form-control"
                      value={newMessage.recipient}
                      onChange={(e) => setNewMessage(prev => ({ ...prev, recipient: e.target.value }))}
                    >
                      <option value="">Select Recipient</option>
                      <option value="hod">Head of Department</option>
                      <option value="lecturer">My Lecturers</option>
                      <option value="advisor">Academic Advisor</option>
                      <option value="admin">System Administrator</option>
                    </select>
                  </div>

                  <div className="form-group">
                    <label htmlFor="subject">Subject</label>
                    <input
                      type="text"
                      id="subject"
                      className="form-control"
                      value={newMessage.subject}
                      onChange={(e) => setNewMessage(prev => ({ ...prev, subject: e.target.value }))}
                      placeholder="Enter message subject"
                    />
                  </div>

                  <div className="form-group">
                    <label htmlFor="message">Message</label>
                    <textarea
                      id="message"
                      className="form-control"
                      rows="6"
                      value={newMessage.message}
                      onChange={(e) => setNewMessage(prev => ({ ...prev, message: e.target.value }))}
                      placeholder="Enter your message"
                    />
                  </div>

                  <button
                    className="btn btn-primary"
                    onClick={handleSendMessage}
                  >
                    Send Message
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </MainLayout>
  );
};

export default CommunicationPage;