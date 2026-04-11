/**
 * Success Alert Component
 */

import React from 'react';
import '../styles/components.css';

export const SuccessAlert = ({ message, onClose }) => {
  return (
    <div className="success-alert">
      <span>{message}</span>
      {onClose && (
        <button onClick={onClose} className="close-btn">×</button>
      )}
    </div>
  );
};

export default SuccessAlert;
