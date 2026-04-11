/**
 * Terms and Conditions Page
 */

import React from 'react';
import AuthLayout from '../layouts/AuthLayout';
import '../styles/pages.css';

export const TermsPage = () => {
  return (
    <AuthLayout>
      <div className="auth-panel">
        <div className="auth-branding">
          <h1>Terms and Conditions</h1>
          <p>Please review the SLUGHub terms before using the system.</p>
        </div>

        <div className="content-card">
          <h2>Usage Policy</h2>
          <p>Use this portal only for authorized academic activities and personal account management.</p>
          <h2>Privacy</h2>
          <p>We protect your account credentials and personal data according to applicable policies.</p>
          <h2>Account Responsibilities</h2>
          <p>Do not share your login details with third parties. Report suspicious activity immediately.</p>
        </div>
      </div>
    </AuthLayout>
  );
};

export default TermsPage;
