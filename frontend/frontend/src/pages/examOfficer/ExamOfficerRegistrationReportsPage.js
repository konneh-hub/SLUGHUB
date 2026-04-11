import React from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const ExamOfficerRegistrationReportsPage = () => {
  const { data, loading, error } = useFetch('/course-registrations/');
  const registrations = data?.results || [];

  const statusSummary = registrations.reduce((summary, registration) => {
    summary[registration.status] = (summary[registration.status] || 0) + 1;
    return summary;
  }, {});

  const exportCSV = () => {
    if (!registrations.length) return;

    const headers = ['Student', 'Course Code', 'Course Title', 'Semester', 'Status', 'Submitted Date', 'Approved Date'];
    const rows = registrations.map(reg => [
      reg.student,
      reg.course,
      reg.course_title,
      reg.semester,
      reg.status,
      reg.submitted_date,
      reg.approved_date || ''
    ]);

    const csvContent = [headers.join(','), ...rows.map(row => row.join(','))].join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'registration_report.csv';
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const columns = [
    { key: 'student', header: 'Student' },
    { key: 'course', header: 'Course Code' },
    { key: 'course_title', header: 'Course Title' },
    { key: 'semester', header: 'Semester' },
    { key: 'status', header: 'Status' },
    { key: 'submitted_date', header: 'Submitted Date' },
    { key: 'approved_date', header: 'Approved Date' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Registration Reports</h1>
          <p>View registration trends and export reports for administrative review.</p>
        </div>

        {error && <ErrorAlert message={error} />}

        <div className="page-actions">
          <button className="btn btn-secondary" onClick={exportCSV} disabled={!registrations.length}>
            Export Report
          </button>
        </div>

        <div className="summary-cards">
          <div className="summary-card">
            <h3>Total Registrations</h3>
            <p className="summary-value">{registrations.length}</p>
          </div>
          {Object.entries(statusSummary).map(([status, count]) => (
            <div key={status} className="summary-card">
              <h3>{status.replace('_', ' ').toUpperCase()}</h3>
              <p className="summary-value">{count}</p>
            </div>
          ))}
        </div>

        {loading ? (
          <LoadingSpinner />
        ) : (
          <DataTable data={registrations} columns={columns} emptyMessage="No registrations available" />
        )}
      </div>
    </MainLayout>
  );
};

export default ExamOfficerRegistrationReportsPage;
