/**
 * Header Component
 * Top navigation bar
 */

import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuthContext } from '../store/AuthContext';
import '../styles/components.css';

export const Header = () => {
  const { user, logout } = useAuthContext();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <header className="header">
      <div className="header-left">
        <Link to="/" className="logo">
          SLUGHub
        </Link>
      </div>
      <div className="header-right">
        {user && (
          <>
            <span className="user-info">
              {user.first_name} {user.last_name}
            </span>
            <button onClick={handleLogout} className="btn-logout">
              Logout
            </button>
          </>
        )}
      </div>
    </header>
  );
};

export default Header;
