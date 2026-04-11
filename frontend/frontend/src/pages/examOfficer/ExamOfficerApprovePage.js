/**
 * Exam Officer Dashboard
 */

import React from 'react';
import { useNavigate } from 'react-router-dom';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert } from '../../components';
import '../../styles/pages.css';

export const ExamOfficerDashboard = () => {
  const navigate = useNavigate();
  const { data, loading, error } = useFetch('/exam-officer-dashboard/');
  const stats = data?.stats || {};
  const recentApprovals = data?.recent_approvals || [];

  const dashboardCards = [
    { key: 'pending_approvals', label: 'Pending Approvals', color: '#f39c12' },
    { key: 'ready_for_publishing', label: 'Ready for Publishing', color: '#27ae60' },
    { key: 'total_processing', label: 'Total in Processing', color: '#3498db' },
    { key: 'published_this_semester', label: 'Published This Semester', color: '#9b59b6' },
  ];

  const quickActions = [
    { label: 'Approve Registrations', path: '/exam-officer/registration-approvals' },
    { label: 'Registration Reports', path: '/exam-officer/registration-reports' },
    { label: 'Approve Results', path: '/exam-officer/approve-results' },
    { label: 'Compile Results', path: '/exam-officer/compile-results' },
    { label: 'Moderate Results', path: '/exam-officer/moderate-results' },
    { label: 'Result Validation', path: '/exam-officer/validate-results' },
    { label: 'Publish Results', path: '/exam-officer/publish-results' },
    { label: 'Results Processing', path: '/exam-officer/results-processing' },
    { label: 'Transcript Management', path: '/exam-officer/transcripts' },
    { label: 'Graduation Management', path: '/exam-officer/graduation' },
    { label: 'Academic Records', path: '/exam-officer/records' },
    { label: 'Reports', path: '/exam-officer/reports' },
  ];

  const statusBreakdown = stats.result_status_breakdown || {};

  return (
    <MainLayout>
      <div className="dashboard">
        <h1>Exam Officer Dashboard</h1>

        {error && <ErrorAlert message={error} />}
        {loading ? (
          <LoadingSpinner />
        ) : (
          <>
            <div className="stats-grid">
              {dashboardCards.map(card => (
                <div key={card.key} className="stat-card" style={{ borderLeft: `4px solid ${card.color}` }}>
                  <h3>{card.label}</h3>
                  <p className="stat-value" style={{ color: card.color }}>{stats[card.key] || 0}</p>
                </div>
              ))}
            </div>

            <div className="dashboard-sections">
              <div className="dashboard-card">
                <h3>Quick Actions</h3>
                <div className="action-buttons">
                  {quickActions.map(action => (
                    <button
                      key={action.path}
                      className="btn btn-primary"
                      onClick={() => navigate(action.path)}
                    >
                      {action.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="dashboard-card">
                <h3>Result Processing Status</h3>
                <div className="status-breakdown">
                  {Object.entries(statusBreakdown).map(([status, count]) => (
                    <div key={status} className="status-item">
                      <span className="status-label">{status.replace('_', ' ').toUpperCase()}</span>
                      <span className="status-count">{count}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="dashboard-card">
                <h3>Recent Approvals</h3>
                {recentApprovals.length ? (
                  <ul className="activity-list">
                    {recentApprovals.map(approval => (
                      <li key={approval.id}>
                        <strong>{approval.course_title}</strong> - {approval.student_name}
                        <div className="meta">
                          Status: {approval.status} | {new Date(approval.approved_date || approval.published_date).toLocaleString()}
                        </div>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p>No recent approvals available.</p>
                )}
              </div>
            </div>
          </>
        )}
      </div>
    </MainLayout>
  );
};

export default ExamOfficerDashboard;
