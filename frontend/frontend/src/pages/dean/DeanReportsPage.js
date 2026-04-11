/**
 * Dean Reports Page
 */

import React, { useState, useEffect, useCallback } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const DeanReportsPage = () => {
  const [reportType, setReportType] = useState('faculty-performance');
  const [reportData, setReportData] = useState([]);
  const [loadingReport, setLoadingReport] = useState(false);
  const [reportError, setReportError] = useState('');

  const generateFacultyPerformanceReport = useCallback(async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/dean/reports/faculty-performance/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        return await response.json();
      }

      const errorPayload = await response.json().catch(() => null);
      throw new Error(errorPayload?.error || 'Failed to fetch faculty performance report');
    } catch (err) {
      console.error('Error fetching faculty performance report:', err);
      throw err;
    }
  }, []);

  const generateLecturerPerformanceReport = useCallback(async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/dean/reports/lecturer-performance/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        return await response.json();
      }

      const errorPayload = await response.json().catch(() => null);
      throw new Error(errorPayload?.error || 'Failed to fetch lecturer performance report');
    } catch (err) {
      console.error('Error fetching lecturer performance report:', err);
      throw err;
    }
  }, []);

  const generateDepartmentComparisonReport = useCallback(async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/dean/reports/department-comparison/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        return await response.json();
      }

      const errorPayload = await response.json().catch(() => null);
      throw new Error(errorPayload?.error || 'Failed to fetch department comparison report');
    } catch (err) {
      console.error('Error fetching department comparison report:', err);
      throw err;
    }
  }, []);

  const loadReport = useCallback(async () => {
    setLoadingReport(true);
    setReportError('');
    try {
      let data = [];
      if (reportType === 'faculty-performance') {
        data = await generateFacultyPerformanceReport();
      } else if (reportType === 'lecturer-performance') {
        data = await generateLecturerPerformanceReport();
      } else if (reportType === 'department-comparison') {
        data = await generateDepartmentComparisonReport();
      }
      setReportData(data);
    } catch (err) {
      console.error('Error loading report:', err);
      setReportError('Could not load report.');
      setReportData([]);
    } finally {
      setLoadingReport(false);
    }
  }, [reportType, generateFacultyPerformanceReport, generateLecturerPerformanceReport, generateDepartmentComparisonReport]);

  useEffect(() => {
    loadReport();
  }, [loadReport]);

  const facultyPerformanceColumns = [
    { key: 'department', label: 'Department' },
    { key: 'total_courses', label: 'Total Courses' },
    { key: 'total_results', label: 'Total Results' },
    { key: 'average_score', label: 'Average Score' },
    { key: 'pass_rate', label: 'Pass Rate (%)' },
  ];

  const lecturerPerformanceColumns = [
    { key: 'lecturer', label: 'Lecturer' },
    { key: 'courses_taught', label: 'Courses Taught' },
    { key: 'total_students', label: 'Total Students' },
    { key: 'average_score', label: 'Average Score' },
    { key: 'pass_rate', label: 'Pass Rate (%)' },
  ];

  const departmentComparisonColumns = [
    { key: 'department', label: 'Department' },
    { key: 'student_count', label: 'Student Count' },
    { key: 'course_count', label: 'Course Count' },
    { key: 'result_count', label: 'Result Count' },
    { key: 'average_score', label: 'Average Score' },
    { key: 'pass_rate', label: 'Pass Rate (%)' },
  ];

  const handleExportReport = () => {
    if (reportData.length === 0) return;

    let filename = '';

    if (reportType === 'faculty-performance') {
      filename = 'faculty_performance_report.csv';
    } else if (reportType === 'lecturer-performance') {
      filename = 'lecturer_performance_report.csv';
    } else if (reportType === 'department-comparison') {
      filename = 'department_comparison_report.csv';
    }

    // Convert to CSV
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
      case 'faculty-performance':
        return (
          <div className="report-section">
            <h2>Faculty Performance Report</h2>
            <DataTable
              data={reportData}
              columns={facultyPerformanceColumns}
              emptyMessage="No faculty performance data available"
            />
          </div>
        );

      case 'lecturer-performance':
        return (
          <div className="report-section">
            <h2>Lecturer Performance Report</h2>
            <DataTable
              data={reportData}
              columns={lecturerPerformanceColumns}
              emptyMessage="No lecturer performance data available"
            />
          </div>
        );

      case 'department-comparison':
        return (
          <div className="report-section">
            <h2>Department Comparison Report</h2>
            <DataTable
              data={reportData}
              columns={departmentComparisonColumns}
              emptyMessage="No department comparison data available"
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
        <h1>Dean Reports</h1>

        <div className="report-controls">
          <div className="form-group">
            <label htmlFor="reportType">Report Type:</label>
            <select
              id="reportType"
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
            >
              <option value="faculty-performance">Faculty Performance</option>
              <option value="lecturer-performance">Lecturer Performance</option>
              <option value="department-comparison">Department Comparison</option>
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
};