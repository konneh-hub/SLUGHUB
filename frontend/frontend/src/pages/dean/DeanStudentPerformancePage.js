/**
 * Dean Student Performance Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable, Card } from '../../components';
import '../../styles/pages.css';

export const DeanStudentPerformancePage = () => {
  const [performanceData, setPerformanceData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchPerformanceData = async () => {
      try {
        const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/dean/student-performance/`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          },
        });

        if (response.ok) {
          const data = await response.json();
          setPerformanceData(data);
        } else {
          const errorData = await response.json().catch(() => null);
          throw new Error(errorData?.error || 'Failed to fetch student performance data');
        }
      } catch (err) {
        console.error('Error fetching student performance data:', err);
        setError('Could not load student performance data.');
      } finally {
        setLoading(false);
      }
    };

    fetchPerformanceData();
  }, []);

  if (loading) return <MainLayout><LoadingSpinner /></MainLayout>;
  if (error) return <MainLayout><ErrorAlert message={error} /></MainLayout>;
  if (!performanceData) return <MainLayout><ErrorAlert message="No student performance data available" /></MainLayout>;

  const { total_students, total_course_results, average_cgpa, performance_trends } = performanceData;

  const trendColumns = [
    { key: 'semester', label: 'Semester' },
    { key: 'total_results', label: 'Total Results' },
    { key: 'average_score', label: 'Average Score' },
    { key: 'pass_rate', label: 'Pass Rate (%)' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <h1>Student Performance</h1>

        {/* Faculty-wide Results Summary */}
        <div className="stats-grid">
          <div className="card">
            <h3>Faculty-wide Results Summary</h3>
            <div className="stat-item">
              <span className="stat-label">Total Students:</span>
              <span className="stat-value">{total_students}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Total Course Results:</span>
              <span className="stat-value">{total_course_results}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Average CGPA:</span>
              <span className="stat-value">{average_cgpa.toFixed(2)}</span>
            </div>
          </div>
        </div>

        {/* Performance Trends */}
        <div className="card">
          <h3>Performance Trends by Semester</h3>
          <DataTable
            data={performance_trends}
            columns={trendColumns}
            emptyMessage="No performance trend data available"
          />
        </div>
      </div>
    </MainLayout>
  );
};
};