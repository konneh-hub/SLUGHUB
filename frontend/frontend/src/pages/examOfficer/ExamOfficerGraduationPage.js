/**
 * Exam Officer Graduation Page
 */

import React, { useState } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const ExamOfficerGraduationPage = () => {
  const { data: studentsData, loading: studentsLoading, error: studentsError } = useFetch('/exam-officer/students/');
  const [selectedProgram, setSelectedProgram] = useState('');
  const [eligibilityCheck, setEligibilityCheck] = useState(null);
  const [checkingEligibility, setCheckingEligibility] = useState(false);

  const students = studentsData || [];

  // Filter students based on program
  const filteredStudents = students.filter(student => {
    const programIdentifier = student.program_name || student.program;
    if (selectedProgram && programIdentifier !== selectedProgram) return false;
    return true;
  });

  // Get unique programs
  const programs = [...new Set(students.map(s => s.program_name || s.program).filter(Boolean))];

  const handleCheckEligibility = async (studentId) => {
    setCheckingEligibility(true);
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/exam-officer/graduation-eligibility/${studentId}/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setEligibilityCheck(data);
      } else {
        setEligibilityCheck({
          studentId,
          eligible: false,
          message: 'Error checking eligibility',
        });
      }
    } catch (err) {
      setEligibilityCheck({
        studentId,
        eligible: false,
        message: 'Error checking eligibility',
      });
    } finally {
      setCheckingEligibility(false);
    }
  };

  const handleClearStudent = () => {
    setEligibilityCheck(null);
  };

  const studentColumns = [
    { key: 'user_name', label: 'Student Name' },
    { key: 'matric_number', label: 'Matric Number' },
    { key: 'level', label: 'Level' },
    { key: 'cgpa', label: 'CGPA' },
    { key: 'classification', label: 'Classification' },
  ];

  const clearanceColumns = [
    { key: 'requirement', label: 'Requirement' },
    { key: 'status', label: 'Status' },
    { key: 'notes', label: 'Notes' },
  ];

  const mockClearanceList = [
    { requirement: 'Academic Requirements', status: 'Met', notes: 'CGPA ≥ 2.0' },
    { requirement: 'Credit Units', status: 'Met', notes: '40 credits completed' },
    { requirement: 'Library Clearance', status: 'Pending', notes: 'Return all books' },
    { requirement: 'Financial Clearance', status: 'Met', notes: 'All fees paid' },
    { requirement: 'Department Clearance', status: 'Met', notes: 'Approved by HOD' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Graduation Management</h1>
          <p>Check graduation eligibility and manage clearance processes</p>
        </div>

        {studentsError && <ErrorAlert message={studentsError} />}

        <div className="graduation-controls">
          <div className="filter-group">
            <label>Filter by Program:</label>
            <select
              value={selectedProgram}
              onChange={(e) => setSelectedProgram(e.target.value)}
            >
              <option value="">All Programs</option>
              {programs.map(programId => (
                <option key={programId} value={programId}>Program {programId}</option>
              ))}
            </select>
          </div>
        </div>

        <div className="graduation-content">
          <div className="students-section">
            <h2>Student Eligibility Check</h2>
            {studentsLoading ? (
              <LoadingSpinner />
            ) : (
              <DataTable
                data={filteredStudents}
                columns={studentColumns}
                actions={[
                  {
                    label: 'Check Eligibility',
                    action: (student) => handleCheckEligibility(student.id),
                    disabled: checkingEligibility
                  }
                ]}
                emptyMessage="No students found"
              />
            )}
          </div>

          {eligibilityCheck && (
            <div className="eligibility-results">
              <h2>Eligibility Check Results</h2>
              <div className={`eligibility-status ${eligibilityCheck.eligible ? 'eligible' : 'not-eligible'}`}>
                <h3>{eligibilityCheck.message}</h3>
                <div className="eligibility-details">
                  <p><strong>CGPA:</strong> {eligibilityCheck.cgpa}</p>
                  <p><strong>Completed Courses:</strong> {eligibilityCheck.completedCourses}</p>
                  <p><strong>Required Courses:</strong> {eligibilityCheck.requiredCourses}</p>
                </div>
                <button className="btn btn-secondary" onClick={handleClearStudent}>
                  Clear
                </button>
              </div>
            </div>
          )}

          <div className="clearance-section">
            <h2>Clearance Checklist</h2>
            <DataTable
              data={mockClearanceList}
              columns={clearanceColumns}
              emptyMessage="No clearance requirements found"
            />
          </div>
        </div>
      </div>
    </MainLayout>
  );
};

export default ExamOfficerGraduationPage;