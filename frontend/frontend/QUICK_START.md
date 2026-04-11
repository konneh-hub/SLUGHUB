/**
 * SLUGHUB Frontend - Quick Start Guide
 */

// ============================================================================
// INSTALLATION
// ============================================================================

1. Navigate to frontend directory
   cd frontend/frontend

2. Install dependencies
   npm install

3. Create .env file
   Copy .env.example to .env
   Update REACT_APP_API_URL to match your backend

4. Start development server
   npm start

The application will open at http://localhost:3000

// ============================================================================
// PROJECT ARCHITECTURE
// ============================================================================

SCALABLE STRUCTURE:
├─ Components (Reusable UI elements)
├─ Pages (Full page components)
├─ Services (API integration layer)
├─ Store (Global state management)
├─ Routes (Navigation & access control)
├─ Layouts (Page templates)
├─ Hooks (Custom logic)
├─ Utils (Helpers & utilities)
├─ Constants (Configuration)
└─ Styles (Global CSS)

// ============================================================================
// CORE FEATURES
// ============================================================================

✅ Authentication
   - Login/Registration
   - Token management
   - Session persistence

✅ Role-Based Access Control
   - 7 different user roles
   - Protected routes
   - Permission checking

✅ Modular Components
   - Header navigation
   - Sidebar menu
   - Loading states
   - Error handling
   - Alerts

✅ API Integration
   - Centralized API client
   - Automatic tokens in requests
   - Error intercepting
   - Token refresh logic

✅ State Management
   - React Context for auth
   - Custom hooks for data fetching
   - Local storage for persistence

✅ Responsive Design
   - Mobile-friendly layouts
   - Collapsible sidebar
   - Adaptive grids
   - Touch-friendly controls

// ============================================================================
// DEVELOPMENT GUIDE
// ============================================================================

Creating a new component:

1. Create file in src/components/
2. Import necessary dependencies
3. Write component logic
4. Export component
5. Add CSS in styles/
6. Import in App.js or where needed

Example:

// src/components/UserCard.js
import React from 'react';

export const UserCard = ({ user }) => {
  return (
    <div className="user-card">
      <h3>{user.name}</h3>
      <p>{user.email}</p>
    </div>
  );
};

export default UserCard;

// ============================================================================
// API SERVICE USAGE
// ============================================================================

All API calls go through service layer:

// Login
import authService from './services/authService';
await authService.login({ username, password });

// Get data
import resultService from './services/resultService';
const results = await resultService.getCourseResults();

// Create data
import userService from './services/userService';
await userService.createUser(userData);

// ============================================================================
// CUSTOM HOOKS
// ============================================================================

useAuth - Manage authentication
const { user, login, logout, isAuthenticated } = useAuth();

useFetch - Fetch data from API
const { data, loading, error, refetch } = useFetch('/endpoint/');

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

// Format GPA
formatGPA(3.85) // Returns "3.85"

// Check user role
hasRole(userRoles, 'lecturer')

// Validate form
validateForm(data, rules)

// ============================================================================
// STYLING
// ============================================================================

Global styles in src/styles/
- index.css (base)
- layouts.css (page layouts)
- components.css (component styles)
- pages.css (page-specific styles)

Utility classes:
.text-center - center text
.p-2 - add padding
.mt-4 - add margin top
.shadow - add shadow
.rounded - add border radius

// ============================================================================
// FOLDER STRUCTURE
// ============================================================================

src/
├─ components/      # UI building blocks
├─ pages/          # Full pages
├─ services/       # API calls
├─ store/          # State management
├─ routes/         # Navigation
├─ layouts/        # Page templates
├─ hooks/          # Reusable logic
├─ utils/          # Helper functions
├─ constants/      # Config values
├─ styles/         # CSS files
├─ App.js          # Main component
└─ index.js        # Entry point

// ============================================================================
// BUILD FOR PRODUCTION
// ============================================================================

npm run build

Creates optimized production build in build/ folder
Ready for deployment to any static hosting

// ============================================================================
// TROUBLESHOOTING
// ============================================================================

Port already in use?
  npm start -- --port 3001

Clear node_modules and reinstall:
  rm -rf node_modules
  npm install

API not connecting?
  Check .env file REACT_APP_API_URL
  Verify backend is running
  Check browser console for errors

// ============================================================================
// NEXT STEPS
// ============================================================================

1. Review the component structure
2. Understand the authentication flow
3. Explore the API services
4. Check the utility functions
5. Read through the hooks
6. Examine the styling system
7. Start building features!

// ============================================================================
// DEPLOYMENT
// ============================================================================

Development:
  npm start

Production Build:
  npm run build
  Deploy build/ folder

Environment Variables:
  Update .env for production API URL

// ============================================================================
// DOCUMENTATION
// ============================================================================

See README_STRUCTURE.md for detailed documentation
See FRONTEND_SETUP.md for comprehensive setup guide
