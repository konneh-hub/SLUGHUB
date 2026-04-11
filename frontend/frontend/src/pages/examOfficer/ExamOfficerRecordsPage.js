/**
 * Exam Officer Academic Records Page
 */

import React, { useState } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert, DataTable } from '../../components';
import '../../styles/pages.css';

export const ExamOfficerRecordsPage = () => {
  const { data: studentsData, loading: studentsLoading, error: studentsError } = useFetch('/exam-officer/students/');
  const [selectedStudent, setSelectedStudent] = useState('');
  const [studentRecords, setStudentRecords] = useState(null);
  const [loadingRecords, setLoadingRecords] = useState(false);

  const students = studentsData || [];

  const handleViewRecords = async () => {
    if (!selectedStudent) return;

    setLoadingRecords(true);
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/exam-officer/records/${selectedStudent}/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setStudentRecords(data);
      } else {
        setStudentRecords(null);
      }
    } catch (err) {
      setStudentRecords(null);
    } finally {
      setLoadingRecords(false);
    }
  };


  const recordColumns = [
    { key: 'course_title', label: 'Course' },
    { key: 'grade', label: 'Grade' },
    { key: 'credit_units', label: 'Credits' },
    { key: 'grade_point', label: 'Grade Point' },
    { key: 'weighted_score', label: 'Weighted Score' },
  ];

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Academic Records</h1>
          <p>View and manage student academic history and GPA calculations</p>
        </div>

        {studentsError && <ErrorAlert message={studentsError} />}

        <div className="records-controls">
          <div className="control-group">
            <label>Select Student:</label>
            <select
              value={selectedStudent}
              onChange={(e) => setSelectedStudent(e.target.value)}
            >
              <option value="">Choose a student...</option>
              {students.map(student => (
                <option key={student.id} value={student.id}>
                  {student.full_name || student.user_name} ({student.matric_number})
                </option>
              ))}
            </select>
          </div>

          <button
            className="btn btn-primary"
            onClick={handleViewRecords}
            disabled={!selectedStudent || loadingRecords}
          >
            {loadingRecords ? 'Loading...' : 'View Academic History'}
          </button>
        </div>

        {studentsLoading ? (
          <LoadingSpinner />
        ) : studentRecords ? (
          <div className="academic-records">
            <div className="student-summary">
              <h2>Academic Summary</h2>
              <div className="summary-grid">
                <div className="summary-item">
                  <label>Student Name:</label>
                  <span>{studentRecords.student_name}</span>
                </div>
                <div className="summary-item">
                  <label>Matric Number:</label>
                  <span>{studentRecords.matric_number}</span>
                </div>
                <div className="summary-item">
                  <label>Program:</label>
                  <span>{studentRecords.program}</span>
                </div>
                <div className="summary-item">
                  <label>Current CGPA:</label>
                  <span>{studentRecords.current_cgpa}</span>
                </div>
                <div className="summary-item">
                  <label>Classification:</label>
                  <span>{studentRecords.classification}</span>
                </div>
              </div>
            </div>

            <div className="semester-records">
              <h2>Semester-by-Semester Records</h2>
              {studentRecords.semesters.map((semester, index) => (
                <div key={index} className="semester-record">
                  <h3>{semester.semester_name}</h3>
                  <div className="semester-stats">
                    <span>Semester GPA: {semester.gpa}</span>
                    <span>Total Credits: {semester.results.reduce((sum, r) => sum + (r.credit_units || 0), 0)}</span>
                  </div>
                  <DataTable
                    data={semester.results}
                    columns={recordColumns}
                    emptyMessage="No courses for this semester"
                  />
                </div>
              ))}
            </div>

            <div className="gpa-analysis">
              <h2>GPA Analysis</h2>
              <div className="analysis-grid">
                <div className="analysis-item">
                  <h3>Overall Performance</h3>
                  <p>CGPA: {studentRecords.current_cgpa}</p>
                  <p>Classification: {studentRecords.classification}</p>
                </div>
                <div className="analysis-item">
                  <h3>GPA Trend</h3>
                  <div className="gpa-trend">
                    {studentRecords.semesters.map((semester, index) => (
                      <div key={index} className="trend-item">
                        <span>{semester.semester_name}:</span>
                        <span>{semester.gpa}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        ) : selectedStudent && !loadingRecords ? (
          <div className="no-data">Select a student and click "View Academic History" to see their records</div>
        ) : null}
      </div>
    </MainLayout>
  );
};

export default ExamOfficerRecordsPage;