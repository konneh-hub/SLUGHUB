/**
 * Loading Spinner Component
 */

import React from 'react';
import '../styles/components.css';

export const LoadingSpinner = ({ size = 'medium' }) => {
  return (
    <div className={`loading-spinner ${size}`}>
      <div className="spinner"></div>
    </div>
  );
};

export default LoadingSpinner;
