/**
 * HOD Reports Page
 */

import React, { useState, useEffect, useCallback } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const HODReportsPage = () => {
  const [reportType, setReportType] = useState('department-performance');
  const [reportData, setReportData] = useState([]);
  const [loadingReport, setLoadingReport] = useState(false);
  const [reportError, setReportError] = useState('');

  const generateDepartmentPerformanceReport = useCallback(async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/hod/reports/department-performance/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        return Array.isArray(data) ? data : [data];
      }

      throw new Error('Failed to fetch department performance report');
    } catch (err) {
      console.error('Error fetching department performance report:', err);
      throw err;
    }
  }, []);

  const generateCoursePerformanceReport = useCallback(async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/hod/reports/course-performance/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        return await response.json();
      }

      throw new Error('Failed to fetch course performance report');
    } catch (err) {
      console.error('Error fetching course performance report:', err);
      throw err;
    }
  }, []);

  const generateLecturerWorkloadReport = useCallback(async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/hod/reports/lecturer-workload/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        return await response.json();
      }

      throw new Error('Failed to fetch lecturer workload report');
    } catch (err) {
      console.error('Error fetching lecturer workload report:', err);
      throw err;
    }
  }, []);

  const loadReport = useCallback(async () => {
    setLoadingReport(true);
    setReportError('');
    try {
      let data = [];
      if (reportType === 'department-performance') {
        data = await generateDepartmentPerformanceReport();
      } else if (reportType === 'course-performance') {
        data = await generateCoursePerformanceReport();
      } else if (reportType === 'lecturer-workload') {
        data = await generateLecturerWorkloadReport();
      }
      setReportData(data);
    } catch (err) {
      console.error('Error loading report:', err);
      setReportError('Could not load report.');
      setReportData([]);
    } finally {
      setLoadingReport(false);
    }
  }, [reportType, generateDepartmentPerformanceReport, generateCoursePerformanceReport, generateLecturerWorkloadReport]);

  useEffect(() => {
    loadReport();
  }, [loadReport]);

  const departmentPerformanceColumns = [
    { key: 'department', label: 'Department' },
    { key: 'total_courses', label: 'Total Courses' },
    { key: 'total_results', label: 'Total Results' },
    { key: 'total_students', label: 'Total Students' },
    { key: 'average_score', label: 'Average Score' },
    { key: 'pass_rate', label: 'Pass Rate (%)' },
  ];

  const coursePerformanceColumns = [
    { key: 'course', label: 'Course Code' },
    { key: 'course_title', label: 'Course Title' },
    { key: 'total_results', label: 'Total Results' },
    { key: 'average_score', label: 'Average Score' },
    { key: 'pass_rate', label: 'Pass Rate (%)' },
    { key: 'credit_units', label: 'Credit Units' },
  ];

  const lecturerWorkloadColumns = [
    { key: 'lecturer', label: 'Lecturer' },
    { key: 'email', label: 'Email' },
    { key: 'courses_assigned', label: 'Courses Assigned' },
    { key: 'total_credit_units', label: 'Total Credit Units' },
    { key: 'total_students', label: 'Total Students' },
  ];

  const handleExportReport = () => {
    if (reportData.length === 0) return;

    let filename = '';
    if (reportType === 'department-performance') {
      filename = 'department_performance_report.csv';
    } else if (reportType === 'course-performance') {
      filename = 'course_performance_report.csv';
    } else if (reportType === 'lecturer-workload') {
      filename = 'lecturer_workload_report.csv';
    }

    const headers = Object.keys(reportData[0]);
    const csvContent = [
      headers.join(','),
      ...reportData.map(row => headers.map(header => row[header]).join(','))
    ].join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);
  };

  const renderReport = () => {
    if (loadingReport) return <LoadingSpinner />;

    switch (reportType) {
      case 'department-performance':
        return (
          <div className="report-section">
            <h2>Department Performance Report</h2>
            <DataTable
              data={reportData}
              columns={departmentPerformanceColumns}
              emptyMessage="No department performance data available"
            />
          </div>
        );

      case 'course-performance':
        return (
          <div className="report-section">
            <h2>Course Performance Report</h2>
            <DataTable
              data={reportData}
              columns={coursePerformanceColumns}
              emptyMessage="No course performance data available"
            />
          </div>
        );

      case 'lecturer-workload':
        return (
          <div className="report-section">
            <h2>Lecturer Workload Report</h2>
            <DataTable
              data={reportData}
              columns={lecturerWorkloadColumns}
              emptyMessage="No lecturer workload data available"
            />
          </div>
        );

      default:
        return <div>Select a report type</div>;
    }
  };

  return (
    <MainLayout>
      <div className="page-container">
        <h1>HOD Reports</h1>

        <div className="report-controls">
          <div className="form-group">
            <label htmlFor="reportType">Report Type:</label>
            <select
              id="reportType"
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
            >
              <option value="department-performance">Department Performance</option>
              <option value="course-performance">Course Performance</option>
              <option value="lecturer-workload">Lecturer Workload</option>
            </select>
          </div>

          <button
            className="btn btn-primary"
            onClick={loadReport}
            disabled={loadingReport}
          >
            {loadingReport ? 'Loading...' : 'Generate Report'}
          </button>

          <button
            className="btn btn-secondary"
            onClick={handleExportReport}
            disabled={reportData.length === 0}
          >
            Export CSV
          </button>
        </div>

        {reportError && <ErrorAlert message={reportError} />}

        {renderReport()}
      </div>
    </MainLayout>
  );
};