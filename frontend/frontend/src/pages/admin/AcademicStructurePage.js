/**
 * Academic Structure Page - University Admin
 * Manages faculties, departments, and programs
 */

import React, { useState } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const AcademicStructurePage = () => {
  const [activeTab, setActiveTab] = useState('faculties');
  const { data: faculties, loading: facultiesLoading, error: facultiesError } = useFetch('/faculties/');
  const { data: departments, loading: departmentsLoading, error: departmentsError } = useFetch('/departments/');
  const { data: programs, loading: programsLoading, error: programsError } = useFetch('/programs/');

  const facultyColumns = [
    { key: 'name', header: 'Faculty Name' },
    { key: 'code', header: 'Code' },
    { key: 'university', header: 'University' },
    { key: 'dean', header: 'Dean' },
  ];

  const departmentColumns = [
    { key: 'name', header: 'Department Name' },
    { key: 'code', header: 'Code' },
    { key: 'faculty', header: 'Faculty' },
    { key: 'hod', header: 'HOD' },
  ];

  const programColumns = [
    { key: 'name', header: 'Program Name' },
    { key: 'code', header: 'Code' },
    { key: 'department', header: 'Department' },
    { key: 'department_code', header: 'Dept Code' },
    { key: 'duration', header: 'Duration' },
    { key: 'level', header: 'Level' },
  ];

  const renderContent = () => {
    switch (activeTab) {
      case 'faculties':
        return (
          <div className="data-section">
            <h2>Faculties</h2>
            {facultiesError && <ErrorAlert message={facultiesError} />}
            {facultiesLoading ? (
              <LoadingSpinner />
            ) : (
              <DataTable
                data={faculties?.results || []}
                columns={facultyColumns}
                emptyMessage="No faculties found"
              />
            )}
          </div>
        );
      case 'departments':
        return (
          <div className="data-section">
            <h2>Departments</h2>
            {departmentsError && <ErrorAlert message={departmentsError} />}
            {departmentsLoading ? (
              <LoadingSpinner />
            ) : (
              <DataTable
                data={departments?.results || []}
                columns={departmentColumns}
                emptyMessage="No departments found"
              />
            )}
          </div>
        );
      case 'programs':
        return (
          <div className="data-section">
            <h2>Programs</h2>
            {programsError && <ErrorAlert message={programsError} />}
            {programsLoading ? (
              <LoadingSpinner />
            ) : (
              <DataTable
                data={programs?.results || []}
                columns={programColumns}
                emptyMessage="No programs found"
              />
            )}
          </div>
        );
      default:
        return null;
    }
  };

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Academic Structure</h1>
        </div>

        <div className="tabs">
          <button
            className={`tab-button ${activeTab === 'faculties' ? 'active' : ''}`}
            onClick={() => setActiveTab('faculties')}
          >
            Faculties
          </button>
          <button
            className={`tab-button ${activeTab === 'departments' ? 'active' : ''}`}
            onClick={() => setActiveTab('departments')}
          >
            Departments
          </button>
          <button
            className={`tab-button ${activeTab === 'programs' ? 'active' : ''}`}
            onClick={() => setActiveTab('programs')}
          >
            Programs
          </button>
        </div>

        <div className="tab-content">
          {renderContent()}
        </div>
      </div>
    </MainLayout>
  );
};

export default AcademicStructurePage;