/**
 * Student Profile Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, SuccessAlert } from '../../components';
import '../../styles/pages.css';

export const ProfilePage = () => {
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [editing, setEditing] = useState(false);
  const [formData, setFormData] = useState({});

  useEffect(() => {
    fetchProfile();
  }, []);

  const fetchProfile = async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/student/profile/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setProfile(data);
        setFormData(data);
      } else {
        const errorData = await response.json().catch(() => null);
        throw new Error(errorData?.error || 'Failed to fetch profile');
      }
    } catch (err) {
      console.error('Error fetching profile:', err);
      setError('Could not load your profile.');
    } finally {
      setLoading(false);
    }
  };

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
  };

  const handleSaveProfile = async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/student/profile/`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
        body: JSON.stringify(formData),
      });

      if (response.ok) {
        const updatedProfile = await response.json();
        setProfile(updatedProfile);
        setEditing(false);
        setSuccess('Profile updated successfully!');
      } else {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to update profile');
      }
    } catch (err) {
      console.error('Error updating profile:', err);
      setError('Failed to update profile.');
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const formDataUpload = new FormData();
    formDataUpload.append('document', file);
    formDataUpload.append('document_type', e.target.name);

    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/student/upload-document/`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
        body: formDataUpload,
      });

      if (response.ok) {
        setSuccess('Document uploaded successfully!');
        fetchProfile(); // Refresh profile data
      } else {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to upload document');
      }
    } catch (err) {
      console.error('Error uploading document:', err);
      setError('Failed to upload document.');
    }
  };

  if (loading) return (
    <MainLayout>
      <LoadingSpinner />
    </MainLayout>
  );

  if (error && !profile) return (
    <MainLayout>
      <ErrorAlert message={error} />
    </MainLayout>
  );

  return (
    <MainLayout>
      <div className="page-container">
        <div className="d-flex justify-content-between align-items-center mb-4">
          <h1>My Profile</h1>
          {!editing ? (
            <button
              className="btn btn-primary"
              onClick={() => setEditing(true)}
            >
              Edit Profile
            </button>
          ) : (
            <div>
              <button
                className="btn btn-success me-2"
                onClick={handleSaveProfile}
              >
                Save
              </button>
              <button
                className="btn btn-secondary"
                onClick={() => {
                  setEditing(false);
                  setFormData(profile);
                }}
              >
                Cancel
              </button>
            </div>
          )}
        </div>

        {error && <ErrorAlert message={error} />}
        {success && <SuccessAlert message={success} />}

        <div className="row">
          <div className="col-md-8">
            <div className="card">
              <div className="card-header">
                <h3>Personal Information</h3>
              </div>
              <div className="card-body">
                <div className="row">
                  <div className="col-md-6">
                    <div className="form-group">
                      <label>First Name</label>
                      {editing ? (
                        <input
                          type="text"
                          className="form-control"
                          name="first_name"
                          value={formData.first_name || ''}
                          onChange={handleInputChange}
                        />
                      ) : (
                        <p className="form-control-plaintext">{profile?.first_name || 'N/A'}</p>
                      )}
                    </div>
                  </div>
                  <div className="col-md-6">
                    <div className="form-group">
                      <label>Last Name</label>
                      {editing ? (
                        <input
                          type="text"
                          className="form-control"
                          name="last_name"
                          value={formData.last_name || ''}
                          onChange={handleInputChange}
                        />
                      ) : (
                        <p className="form-control-plaintext">{profile?.last_name || 'N/A'}</p>
                      )}
                    </div>
                  </div>
                </div>

                <div className="row">
                  <div className="col-md-6">
                    <div className="form-group">
                      <label>Email</label>
                      <p className="form-control-plaintext">{profile?.email || 'N/A'}</p>
                    </div>
                  </div>
                  <div className="col-md-6">
                    <div className="form-group">
                      <label>Phone</label>
                      {editing ? (
                        <input
                          type="tel"
                          className="form-control"
                          name="phone"
                          value={formData.phone || ''}
                          onChange={handleInputChange}
                        />
                      ) : (
                        <p className="form-control-plaintext">{profile?.phone || 'N/A'}</p>
                      )}
                    </div>
                  </div>
                </div>

                <div className="row">
                  <div className="col-md-6">
                    <div className="form-group">
                      <label>Matriculation Number</label>
                      <p className="form-control-plaintext">{profile?.matric_number || 'N/A'}</p>
                    </div>
                  </div>
                  <div className="col-md-6">
                    <div className="form-group">
                      <label>Program</label>
                      <p className="form-control-plaintext">{profile?.program || 'N/A'}</p>
                    </div>
                  </div>
                </div>

                <div className="row">
                  <div className="col-md-6">
                    <div className="form-group">
                      <label>Level</label>
                      <p className="form-control-plaintext">{profile?.level || 'N/A'}</p>
                    </div>
                  </div>
                  <div className="col-md-6">
                    <div className="form-group">
                      <label>Enrollment Date</label>
                      <p className="form-control-plaintext">{profile?.enrollment_date || 'N/A'}</p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="col-md-4">
            <div className="card">
              <div className="card-header">
                <h3>Document Upload</h3>
              </div>
              <div className="card-body">
                <div className="form-group">
                  <label>Passport Photo</label>
                  <input
                    type="file"
                    className="form-control"
                    name="passport_photo"
                    accept="image/*"
                    onChange={handleFileUpload}
                  />
                  {profile?.passport_photo && (
                    <small className="text-success">✓ Uploaded</small>
                  )}
                </div>

                <div className="form-group">
                  <label>Birth Certificate</label>
                  <input
                    type="file"
                    className="form-control"
                    name="birth_certificate"
                    accept=".pdf,.jpg,.jpeg,.png"
                    onChange={handleFileUpload}
                  />
                  {profile?.birth_certificate && (
                    <small className="text-success">✓ Uploaded</small>
                  )}
                </div>

                <div className="form-group">
                  <label>Academic Certificates</label>
                  <input
                    type="file"
                    className="form-control"
                    name="academic_certificates"
                    accept=".pdf,.jpg,.jpeg,.png"
                    multiple
                    onChange={handleFileUpload}
                  />
                  {profile?.academic_certificates && (
                    <small className="text-success">✓ Uploaded</small>
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </MainLayout>
  );
};

export default ProfilePage;