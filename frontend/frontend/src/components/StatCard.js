/**
 * StatCard Component
 * Displays statistical information in a card format
 */

import React from 'react';
import './StatCard.css';

export const StatCard = ({ title, value, icon, className = '' }) => {
  return (
    <div className={`stat-card ${className}`}>
      <div className="stat-icon">
        {icon}
      </div>
      <div className="stat-content">
        <h3 className="stat-title">{title}</h3>
        <p className="stat-value">{value}</p>
      </div>
    </div>
  );
};