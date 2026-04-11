/**
 * Admin Settings Page
 */

import React from 'react';
import MainLayout from '../../layouts/MainLayout';
import '../../styles/pages.css';

export const SettingsPage = () => {
  return (
    <MainLayout>
      <div className="dashboard">
        <h1>System Settings</h1>
        <p>This page is restricted to system administrators. Configure system and university settings here.</p>
      </div>
    </MainLayout>
  );
};

export default SettingsPage;
