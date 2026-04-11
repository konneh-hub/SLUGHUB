/**
 * Lecturer Scores Entry Page
 */

import React from 'react';
import MainLayout from '../../layouts/MainLayout';
import '../../styles/pages.css';

export const ScoresPage = () => {
  return (
    <MainLayout>
      <div className="dashboard">
        <h1>Enter Scores</h1>
        <p>This page is restricted to lecturers. Use this area to submit and manage course scores.</p>
      </div>
    </MainLayout>
  );
};

export default ScoresPage;
