/**
 * Main App Component
 * Entry point for the SLUGHUB application
 */

import React from 'react';
import { AuthProvider } from './store/AuthContext';
import AppRoutes from './routes';
import './styles/index.css';
import './styles/layouts.css';
import './styles/auth.css';
import './styles/components.css';
import './styles/pages.css';

function App() {
  return (
    <AuthProvider>
      <AppRoutes />
    </AuthProvider>
  );
}

export default App;
