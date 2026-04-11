/**
 * Dean Faculty Management Page
 */

import React, { useState, useEffect } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const DeanFacultyManagementPage = () => {
  const [managementData, setManagementData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchManagementData = async () => {
      try {
        const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/dean/faculty-management/`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          },
        });

        if (response.ok) {
          const data = await response.json();
          setManagementData(data);
        } else {
          const errorData = await response.json().catch(() => null);
          throw new Error(errorData?.error || 'Failed to fetch faculty management data');
        }
      } catch (err) {
        console.error('Error fetching faculty management data:', err);
        setError('Could not load faculty management data.');
      } finally {
        setLoading(false);
      }
    };

    fetchManagementData();
  }, []);

  if (loading) return <MainLayout><LoadingSpinner /></MainLayout>;
  if (error) return <MainLayout><ErrorAlert message={error} /></MainLayout>;
  if (!managementData) return <MainLayout><ErrorAlert message="No faculty management data available" /></MainLayout>;

  const { departments, staff } = managementData;

  const departmentColumns = [
    { key: 'name', label: 'Department Name' },
    { key: 'code', label: 'Code' },
    { key: 'hod__name', label: 'HOD' },
    { key: 'total_courses', label: 'Total Courses' },
    { key: 'total_results', label: 'Total Results' },
    { key: 'published_results', label: 'Published Results' },
    { key: 'completion_rate', label: 'Completion Rate (%)' },
  ];

  const staffColumns = [
    { key: 'name', label: 'Name' },
    { key: 'email', label: 'Email' },
    { key: 'roles', label: 'Roles' },
    { key: 'department', label: 'Department' },
    { key: 'courses_taught', label: 'Courses Taught' },
    { key: 'results_managed', label: 'Results Managed' },
    { key: 'is_active', label: 'Active' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <h1>Faculty Management</h1>

        {/* Departments List */}
        <div className="card">
          <h3>Departments Overview</h3>
          <DataTable
            data={departments}
            columns={departmentColumns}
            emptyMessage="No departments available"
          />
        </div>

        {/* Staff Overview */}
        <div className="card">
          <h3>Staff Overview</h3>
          <DataTable
            data={staff}
            columns={staffColumns}
            emptyMessage="No staff data available"
          />
        </div>
      </div>
    </MainLayout>
  );
};
};