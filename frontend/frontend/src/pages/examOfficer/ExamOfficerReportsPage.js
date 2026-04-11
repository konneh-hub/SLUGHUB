/**
 * Exam Officer Reports Page
 */

import React, { useState, useEffect, useCallback } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const ExamOfficerReportsPage = () => {
  const [reportType, setReportType] = useState('result-analysis');
  const [selectedSemester, setSelectedSemester] = useState('');
  const [selectedCourse] = useState('');
  const [reportData, setReportData] = useState([]);
  const [loadingReport, setLoadingReport] = useState(false);
  const [reportError, setReportError] = useState('');

  const generateResultAnalysis = useCallback(async () => {
    try {
      const params = new URLSearchParams();
      if (selectedSemester) params.append('semester', selectedSemester);
      if (selectedCourse) params.append('course', selectedCourse);

      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/exam-officer/reports/result-analysis/?${params}`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        return await response.json();
      }

      const errorPayload = await response.json().catch(() => null);
      throw new Error(errorPayload?.error || 'Failed to fetch result analysis');
    } catch (err) {
      console.error('Error fetching result analysis:', err);
      throw err;
    }
  }, [selectedSemester, selectedCourse]);

  const generateGraduationReport = useCallback(async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/exam-officer/reports/graduation/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        return await response.json();
      }

      const errorPayload = await response.json().catch(() => null);
      throw new Error(errorPayload?.error || 'Failed to fetch graduation report');
    } catch (err) {
      console.error('Error fetching graduation report:', err);
      throw err;
    }
  }, []);

  const loadReport = useCallback(async () => {
    setLoadingReport(true);
    setReportError('');
    try {
      let data = [];
      if (reportType === 'result-analysis') {
        data = await generateResultAnalysis();
      } else if (reportType === 'graduation') {
        data = await generateGraduationReport();
      }
      setReportData(data);
    } catch (err) {
      console.error('Error loading report:', err);
      setReportError('Could not load report.');
      setReportData([]);
    } finally {
      setLoadingReport(false);
    }
  }, [reportType, generateResultAnalysis, generateGraduationReport]);

  useEffect(() => {
    loadReport();
  }, [loadReport]);

  const analysisColumns = [
    { key: 'course_code', label: 'Course Code' },
    { key: 'course_title', label: 'Course Title' },
    { key: 'total_students', label: 'Total Students' },
    { key: 'pass_rate', label: 'Pass Rate (%)' },
  ];

  const graduationColumns = [
    { key: 'program', label: 'Program' },
    { key: 'total_students', label: 'Total Students' },
    { key: 'eligible_students', label: 'Eligible Students' },
    { key: 'not_eligible_students', label: 'Not Eligible Students' },
    { key: 'eligibility_rate', label: 'Eligibility Rate (%)' },
  ];

  const handleExportReport = () => {
    if (reportData.length === 0) return;

    let filename = '';

    if (reportType === 'result-analysis') {
      filename = 'result_analysis_report.csv';
    } else if (reportType === 'graduation') {
      filename = 'graduation_report.csv';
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
      case 'result-analysis':
        return (
          <div className="report-section">
            <h2>Result Analysis Report</h2>
            <DataTable
              data={reportData}
              columns={analysisColumns}
              emptyMessage="No result data available"
            />
          </div>
        );

      case 'graduation':
        return (
          <div className="report-section">
            <h2>Graduation Report</h2>
            <DataTable
              data={reportData}
              columns={graduationColumns}
              emptyMessage="No graduation data available"
            />
          </div>
        );

      default:
        return <div className="no-data">Select a report type to view</div>;
    }
  };

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Reports</h1>
          <p>Generate and view academic reports and analytics</p>
        </div>

        {reportError && <ErrorAlert message={reportError} />}

        <div className="reports-controls">
          <div className="control-group">
            <label>Report Type:</label>
            <select
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
            >
              <option value="result-analysis">Result Analysis</option>
              <option value="graduation">Graduation Report</option>
            </select>
          </div>

          <div className="control-group">
            <label>Semester:</label>
            <select
              value={selectedSemester}
              onChange={(e) => setSelectedSemester(e.target.value)}
            >
              <option value="">All Semesters</option>
              {/* Would populate with actual semesters */}
            </select>
          </div>

          <button
            className="btn btn-secondary"
            onClick={handleExportReport}
          >
            Export Report
          </button>
        </div>

        <div className="reports-content">
          {renderReport()}
        </div>
      </div>
    </MainLayout>
  );
};

export default ExamOfficerReportsPage;