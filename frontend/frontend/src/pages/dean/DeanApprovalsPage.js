/**
 * Dean Approvals Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const DeanApprovalsPage = () => {
  const [approvalsData, setApprovalsData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [actionLoading, setActionLoading] = useState(false);

  useEffect(() => {
    fetchApprovalsData();
  }, []);

  const fetchApprovalsData = async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/dean/approvals/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setApprovalsData(data);
      } else {
        const errorData = await response.json().catch(() => null);
        throw new Error(errorData?.error || 'Failed to fetch approvals data');
      }
    } catch (err) {
      console.error('Error fetching approvals data:', err);
      setError('Could not load approvals data.');
    } finally {
      setLoading(false);
    }
  };

  const handleApproveResult = async (resultId) => {
    setActionLoading(true);
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/dean/approvals/approve/${resultId}/`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          'Content-Type': 'application/json',
        },
      });

      if (response.ok) {
        // Refresh data
        await fetchApprovalsData();
      } else {
        const errorData = await response.json().catch(() => null);
        throw new Error(errorData?.error || 'Failed to approve result');
      }
    } catch (err) {
      console.error('Error approving result:', err);
      setError('Could not approve result.');
    } finally {
      setActionLoading(false);
    }
  };

  const handleRejectResult = async (resultId, rejectionReason) => {
    setActionLoading(true);
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/dean/approvals/reject/${resultId}/`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ rejection_reason: rejectionReason }),
      });

      if (response.ok) {
        // Refresh data
        await fetchApprovalsData();
      } else {
        const errorData = await response.json().catch(() => null);
        throw new Error(errorData?.error || 'Failed to reject result');
      }
    } catch (err) {
      console.error('Error rejecting result:', err);
      setError('Could not reject result.');
    } finally {
      setActionLoading(false);
    }
  };

  if (loading) return <MainLayout><LoadingSpinner /></MainLayout>;
  if (error) return <MainLayout><ErrorAlert message={error} /></MainLayout>;
  if (!approvalsData) return <MainLayout><ErrorAlert message="No approvals data available" /></MainLayout>;

  const { pending_result_approvals, pending_registration_approvals } = approvalsData;

  const resultApprovalColumns = [
    { key: 'course__code', label: 'Course' },
    { key: 'student', label: 'Student' },
    { key: 'semester', label: 'Semester' },
    { key: 'submitted_by', label: 'Submitted By' },
    { key: 'ca_score', label: 'CA Score' },
    { key: 'exam_score', label: 'Exam Score' },
    { key: 'total_score', label: 'Total Score' },
    { key: 'grade', label: 'Grade' },
    { key: 'submitted_date', label: 'Submitted Date' },
    {
      key: 'actions',
      label: 'Actions',
      render: (row) => (
        <div className="action-buttons">
          <button
            className="btn btn-success btn-sm"
            onClick={() => handleApproveResult(row.id)}
            disabled={actionLoading}
          >
            Approve
          </button>
          <button
            className="btn btn-danger btn-sm"
            onClick={() => handleRejectResult(row.id, 'Rejected by Dean')}
            disabled={actionLoading}
          >
            Reject
          </button>
        </div>
      ),
    },
  ];

  const registrationApprovalColumns = [
    { key: 'student', label: 'Student' },
    { key: 'course__code', label: 'Course' },
    { key: 'course__title', label: 'Course Title' },
    { key: 'semester', label: 'Semester' },
    { key: 'requested_date', label: 'Requested Date' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <h1>Dean Approvals</h1>

        {/* Department Submissions */}
        <div className="card">
          <h3>Pending Result Approvals</h3>
          <DataTable
            data={pending_result_approvals}
            columns={resultApprovalColumns}
            emptyMessage="No pending result approvals"
          />
        </div>

        {/* Academic Requests */}
        <div className="card">
          <h3>Pending Registration Approvals</h3>
          <DataTable
            data={pending_registration_approvals}
            columns={registrationApprovalColumns}
            emptyMessage="No pending registration approvals"
          />
        </div>
      </div>
    </MainLayout>
  );
};
};