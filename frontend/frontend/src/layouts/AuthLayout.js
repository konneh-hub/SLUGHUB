/**
 * Auth Layout Component
 * Layout for authentication pages (login, register)
 */

import React from 'react';
import '../styles/layouts.css';

export const AuthLayout = ({ children }) => {
  return (
    <div className="auth-layout">
      <div className="auth-container">
        <div className="auth-header">
          <h1>SLUGHub</h1>
          <p>Academic Grading System</p>
        </div>
        {children}
      </div>
    </div>
  );
};

export default AuthLayout;
