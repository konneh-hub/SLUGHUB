/**
 * Unauthorized Page
 */

import React from 'react';
import { Link } from 'react-router-dom';
import '../styles/pages.css';

export const UnauthorizedPage = () => {
  return (
    <div className="error-page">
      <div className="error-content">
        <h1>403</h1>
        <h2>Access Denied</h2>
        <p>You don't have permission to access this resource.</p>
        <Link to="/dashboard" className="btn-primary">
          Go to Dashboard
        </Link>
      </div>
    </div>
  );
};

export default UnauthorizedPage;
