# SLUGHUB Frontend

A scalable and maintainable React application for the SLUGHUB Academic Grading System.

## Project Structure

```
src/
├── components/          # Reusable UI components
├── pages/              # Page components
│   ├── admin/
│   ├── student/
│   └── lecturer/
├── services/           # API services
├── store/              # Context/State management
├── routes/             # Route configuration
├── layouts/            # Layout components
├── hooks/              # Custom hooks
├── utils/              # Utility functions
├── constants/          # Constants and config
├── styles/             # Global styles
└── App.js
```

## Key Features

- **Authentication**: Login, Register, Token Management
- **Role-Based Access Control**: System Admin, University Admin, Staff, Students
- **Dashboard**: Role-specific dashboards
- **Responsive Design**: Mobile-friendly UI
- **API Integration**: Seamless backend integration

## Installation

```bash
npm install
```

## Development

```bash
npm start
```

Runs the app in development mode at [http://localhost:3000](http://localhost:3000).

## Build

```bash
npm run build
```

Builds the app for production to the `build` folder.

## Environment Variables

Create a `.env` file:

```
REACT_APP_API_URL=http://localhost:8000/api
```

## Testing

```bash
npm test
```

## Architecture

### Services
- `api.js` - Axios configuration with interceptors
- `authService.js` - Authentication operations
- `userService.js` - User management
- `resultService.js` - Results and grades

### Hooks
- `useAuth` - Authentication state and operations
- `useFetch` - Data fetching with loading/error states

### Utilities
- `rbac.js` - Role-based access control helpers
- `validation.js` - Form validation
- `formatting.js` - Data formatting utilities

### Components
- `Header` - Navigation header
- `Sidebar` - Navigation menu
- `LoadingSpinner` - Loading indicator
- `ErrorAlert` - Error messages
- `SuccessAlert` - Success messages

## Authentication Flow

1. User logs in or registers
2. Credentials sent to `/api/register/` or `/api/token/`
3. Access token stored in localStorage
4. Token included in all API requests
5. Automatic redirect on 401 (Unauthorized)

## Role-Based Permissions

- **System Admin**: Full access to all modules
- **University Admin**: University-level management
- **Dean**: Faculty result approval
- **HOD**: Department result submission
- **Lecturer**: Score entry and management
- **Exam Officer**: Result approval and publishing
- **Student**: View own results and GPA

## Scalability Considerations

- Modular component structure for easy expansion
- Service layer separates API logic from UI
- Custom hooks for reusable state logic
- Context API for global state management
- Utility functions for common operations
- Clear folder organization for navigation

## Maintainability

- Consistent naming conventions
- Comprehensive comments and documentation
- Separation of concerns
- Reusable components
- DRY (Don't Repeat Yourself) principles
- Error handling throughout
