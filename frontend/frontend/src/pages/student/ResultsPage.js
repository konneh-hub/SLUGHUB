/**
 * Student Results Page
 */

import React from 'react';
import MainLayout from '../../layouts/MainLayout';
import '../../styles/pages.css';

export const ResultsPage = () => {
  return (
    <MainLayout>
      <div className="dashboard">
        <h1>My Results</h1>
        <p>Only students can view this page. Student result details will be displayed here.</p>
      </div>
    </MainLayout>
  );
};

export default ResultsPage;
