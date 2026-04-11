/**
 * Exam Officer Transcripts Page
 */

import React, { useState } from 'react';
import MainLayout from '../../layouts/MainLayout';
import { useFetch } from '../../hooks';
import { LoadingSpinner, ErrorAlert } from '../../components';
import '../../styles/pages.css';

export const ExamOfficerTranscriptsPage = () => {
  const { data: studentsData, loading: studentsLoading, error: studentsError } = useFetch('/exam-officer/students/');
  const [selectedStudent, setSelectedStudent] = useState('');
  const [transcriptData, setTranscriptData] = useState(null);
  const [loadingTranscript, setLoadingTranscript] = useState(false);

  const students = studentsData || [];

  const handleGenerateTranscript = async () => {
    if (!selectedStudent) return;

    setLoadingTranscript(true);
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000/api'}/exam-officer/transcripts/${selectedStudent}/`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setTranscriptData(data);
      } else {
        setTranscriptData(null);
      }
    } catch (err) {
      setTranscriptData(null);
    } finally {
      setLoadingTranscript(false);
    }
  };

  const handleExportTranscript = () => {
    if (!transcriptData) return;

    // Simple CSV export (in a real app, you'd generate a proper PDF)
    const csvContent = [
      ['Course', 'Grade', 'Credit Units', 'Grade Point', 'Weighted Score'],
      ...transcriptData.semesters.flatMap(semester =>
        semester.results.map(result => [
          result.course_title,
          result.grade,
          result.credit_units,
          result.grade_point,
          result.weighted_score
        ])
      )
    ].map(row => row.join(',')).join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `transcript_${selectedStudent}.csv`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const handlePrintTranscript = () => {
    window.print();
  };

  return (
    <MainLayout>
      <div className="page-container">
        <div className="page-header">
          <h1>Transcript Management</h1>
          <p>Generate, view, and export student transcripts</p>
        </div>

        {studentsError && <ErrorAlert message={studentsError} />}

        <div className="transcript-controls">
          <div className="control-group">
            <label>Select Student:</label>
            <select
              value={selectedStudent}
              onChange={(e) => setSelectedStudent(e.target.value)}
            >
              <option value="">Choose a student...</option>
              {students.map(student => (
                <option key={student.id} value={student.id}>
                  {student.full_name || student.user_name || student.matric_number} ({student.matric_number})
                </option>
              ))}
            </select>
          </div>

          <div className="control-buttons">
            <button
              className="btn btn-primary"
              onClick={handleGenerateTranscript}
              disabled={!selectedStudent || loadingTranscript}
            >
              {loadingTranscript ? 'Generating...' : 'Generate Transcript'}
            </button>

            {transcriptData && (
              <>
                <button
                  className="btn btn-secondary"
                  onClick={handleExportTranscript}
                >
                  Export CSV
                </button>
                <button
                  className="btn btn-secondary"
                  onClick={handlePrintTranscript}
                >
                  Print
                </button>
              </>
            )}
          </div>
        </div>

        {studentsLoading ? (
          <LoadingSpinner />
        ) : transcriptData ? (
          <div className="transcript-display">
            <div className="transcript-header">
              <h2>Academic Transcript</h2>
              <p><strong>Student:</strong> {transcriptData.student_name}</p>
              <p><strong>Matric Number:</strong> {transcriptData.matric_number}</p>
              <p><strong>Program:</strong> {transcriptData.program}</p>
              <p><strong>Current CGPA:</strong> {transcriptData.current_cgpa}</p>
              <p><strong>Classification:</strong> {transcriptData.classification}</p>
            </div>

            {transcriptData.semesters.map((semester, index) => (
              <div key={index} className="semester-section">
                <h3>{semester.semester_name}</h3>
                <table className="transcript-table">
                  <thead>
                    <tr>
                      <th>Course</th>
                      <th>Grade</th>
                      <th>Credit Units</th>
                      <th>Grade Point</th>
                      <th>Weighted Score</th>
                    </tr>
                  </thead>
                  <tbody>
                    {semester.results.map((result, idx) => (
                      <tr key={idx}>
                        <td>{result.course_title}</td>
                        <td>{result.grade}</td>
                        <td>{result.credit_units}</td>
                        <td>{result.grade_point}</td>
                        <td>{result.weighted_score}</td>
                      </tr>
                    ))}
                  </tbody>
                  <tfoot>
                    <tr>
                      <td colSpan="4"><strong>Semester GPA:</strong></td>
                      <td><strong>{semester.gpa}</strong></td>
                    </tr>
                  </tfoot>
                </table>
              </div>
            ))}
          </div>
        ) : selectedStudent && !loadingTranscript ? (
          <div className="no-data">Click "Generate Transcript" to view student academic record</div>
        ) : null}
      </div>
    </MainLayout>
  );
};

export default ExamOfficerTranscriptsPage;