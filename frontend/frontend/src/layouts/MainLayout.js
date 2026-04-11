/**
 * Main Layout Component
 * Provides common layout structure for all pages
 */

import React from 'react';
import Header from '../components/Header';
import Sidebar from '../components/Sidebar';
import '../styles/layouts.css';

export const MainLayout = ({ children }) => {
  return (
    <div className="main-layout">
      <Header />
      <div className="layout-container">
        <Sidebar />
        <main className="layout-content">
          {children}
        </main>
      </div>
    </div>
  );
};

export default MainLayout;
