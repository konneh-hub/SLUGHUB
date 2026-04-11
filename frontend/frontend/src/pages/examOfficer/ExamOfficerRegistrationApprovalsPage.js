import React, { useState } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import registrationService from '../../services/registrationService';
import '../../styles/pages.css';

export const ExamOfficerRegistrationApprovalsPage = () => {
  const { data, loading, error, refetch } = useFetch('/course-registrations/?status=pending');
  const [selectedRegistrations, setSelectedRegistrations] = useState([]);
  const [actionLoading, setActionLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState('');

  const registrations = data?.results || [];

  const columns = [
    { key: 'student', header: 'Student' },
    { key: 'course', header: 'Course Code' },
    { key: 'course_title', header: 'Course Title' },
    { key: 'semester', header: 'Semester' },
    { key: 'submitted_date', header: 'Submitted Date' },
    { key: 'status', header: 'Status' },
  ];

  const handleSelectRegistration = (registrationId) => {
    setSelectedRegistrations(prev =>
      prev.includes(registrationId)
        ? prev.filter(id => id !== registrationId)
        : [...prev, registrationId]
    );
  };

  const handleApprove = async () => {
    if (!selectedRegistrations.length) return;
    setActionLoading(true);
    setActionMessage('');

    try {
      await Promise.all(selectedRegistrations.map(id => registrationService.approveRegistration(id)));
      setActionMessage(`Approved ${selectedRegistrations.length} registration(s).`);
      setSelectedRegistrations([]);
      refetch();
    } catch (err) {
      setActionMessage(`Error approving registrations: ${err.detail || err.message || err}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleReject = async () => {
    if (!selectedRegistrations.length) return;
    const reason = window.prompt('Enter rejection reason:');
    if (!reason) return;

    setActionLoading(true);
    setActionMessage('');

    try {
      await Promise.all(selectedRegistrations.map(id => registrationService.rejectRegistration(id, reason)));
      setActionMessage(`Rejected ${selectedRegistrations.length} registration(s).`);
      setSelectedRegistrations([]);
      refetch();
    } catch (err) {
      setActionMessage(`Error rejecting registrations: ${err.detail || err.message || err}`);
    } finally {
      setActionLoading(false);
    }
  };

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Approve Course Registrations</h1>
          <p>Review and approve pending course registrations submitted by students.</p>
        </div>

        {error && <ErrorAlert message={error} />}
        {actionMessage && (
          <div className={`alert ${actionMessage.includes('Error') ? 'alert-error' : 'alert-success'}`}>
            {actionMessage}
          </div>
        )}

        <div className="page-actions">
          <button className="btn btn-success" onClick={handleApprove} disabled={!selectedRegistrations.length || actionLoading}>
            {actionLoading ? 'Processing...' : `Approve Selected (${selectedRegistrations.length})`}
          </button>
          <button className="btn btn-danger" onClick={handleReject} disabled={!selectedRegistrations.length || actionLoading}>
            {actionLoading ? 'Processing...' : `Reject Selected (${selectedRegistrations.length})`}
          </button>
        </div>

        {loading ? (
          <LoadingSpinner />
        ) : (
          <DataTable
            data={registrations}
            columns={columns}
            emptyMessage="No pending course registrations"
            selectable
            selectedItems={selectedRegistrations}
            onSelectItem={handleSelectRegistration}
          />
        )}
      </div>
    </MainLayout>
  );
};

export default ExamOfficerRegistrationApprovalsPage;
