/**
 * Privacy Policy Page
 */

import React from 'react';
import AuthLayout from '../layouts/AuthLayout';
import '../styles/pages.css';

export const PrivacyPage = () => {
  return (
    <AuthLayout>
      <div className="auth-panel">
        <div className="auth-branding">
          <h1>Privacy Policy</h1>
          <p>SLUGHub protects your personal information and academic data.</p>
        </div>

        <div className="content-card">
          <h2>Data Collection</h2>
          <p>We only collect information necessary for authentication and academic services.</p>
          <h2>Data Use</h2>
          <p>Your data is used to deliver role-based academic dashboards and secure registration services.</p>
          <h2>Security</h2>
          <p>We use secure authentication and access controls to keep your account safe.</p>
        </div>
      </div>
    </AuthLayout>
  );
};

export default PrivacyPage;
