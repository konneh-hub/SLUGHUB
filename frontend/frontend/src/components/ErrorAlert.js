/**
 * Error Alert Component
 */

import React from 'react';
import '../styles/components.css';

export const ErrorAlert = ({ message, onClose }) => {
  return (
    <div className="error-alert">
      <span>{message}</span>
      {onClose && (
        <button onClick={onClose} className="close-btn">×</button>
      )}
    </div>
  );
};

export default ErrorAlert;
