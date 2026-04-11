/**
 * HOD / Dean Review Page
 */

import React from 'react';
import MainLayout from '../../layouts/MainLayout';
import '../../styles/pages.css';

export const HodReviewPage = () => {
  return (
    <MainLayout>
      <div className="dashboard">
        <h1>Review Results</h1>
        <p>This page is reserved for HOD and Dean roles. Review and approve departmental results here.</p>
      </div>
    </MainLayout>
  );
};

export default HodReviewPage;
