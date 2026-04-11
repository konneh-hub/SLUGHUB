/**
 * Student GPA Page
 */

import React from 'react';
import MainLayout from '../../layouts/MainLayout';
import '../../styles/pages.css';

export const GpaPage = () => {
  return (
    <MainLayout>
      <div className="dashboard">
        <h1>My GPA</h1>
        <p>This page is only available to students. GPA and academic standing details will appear here.</p>
      </div>
    </MainLayout>
  );
};

export default GpaPage;
