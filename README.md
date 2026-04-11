# SLUGHUB - Academic Grading System

![SLUGHUB Logo](frontend/frontend/public/slughub.png)

A comprehensive academic grading system built with Django REST Framework (backend) and React (frontend) to manage student grades, courses, and academic records for universities and institutions.

## 📋 Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [API Documentation](#api-documentation)
- [User Roles & Permissions](#user-roles--permissions)
- [Database Schema](#database-schema)
- [Testing](#testing)
- [Deployment](#deployment)
- [Contributing](#contributing)
- [License](#license)

## ✨ Features

### 🎓 Student Management
- Student profile management with academic records
- GPA and CGPA calculation and tracking
- Course registration and enrollment
- Transcript generation
- Academic performance analytics

### 👨‍🏫 Lecturer Features
- Course management and assignment
- Grade submission and management
- Student assessment tracking
- Communication tools
- Results summary and reporting

### 🎓 Academic Administration
- **HOD (Head of Department)**: Department-level oversight, course coordination, staff management
- **Dean**: Faculty-level management, program oversight, academic policy implementation
- **Exam Officer**: Examination coordination, results processing, academic integrity
- **System Admin**: Full system administration, user management, configuration

### 🏫 Institutional Management
- Multi-university support
- Faculty and department management
- Program and course catalog management
- Academic session management
- Grading configuration per institution

### 🔐 Security & Authentication
- JWT-based authentication with refresh tokens
- Role-based access control (RBAC)
- Secure API endpoints with proper permissions
- Session management and auto-logout
- Password reset functionality

### 📊 Reporting & Analytics
- Comprehensive dashboards for all user roles
- Grade distribution analytics
- Academic performance reports
- Audit logging and security events
- Bulk data import/export capabilities

## 🛠 Tech Stack

### Backend
- **Framework**: Django 6.0.4 with Django REST Framework
- **Database**: SQLite (development) / PostgreSQL (production)
- **Authentication**: JWT tokens with django-rest-framework-simplejwt
- **API Documentation**: Django REST Framework browsable API
- **File Handling**: openpyxl for Excel file processing

### Frontend
- **Framework**: React 19.2.5
- **Routing**: React Router DOM 6.30.3
- **HTTP Client**: Axios 1.15.0
- **Styling**: Custom CSS with responsive design
- **State Management**: React Context API
- **Build Tool**: Create React App

### Development Tools
- **Version Control**: Git
- **Package Management**: pip (Python), npm (Node.js)
- **Code Quality**: ESLint, Prettier
- **Testing**: Django Test Framework, React Testing Library

## 📁 Project Structure

```
SLUGHUB/
├── backend/                          # Django backend application
│   ├── config/                       # Django project settings
│   │   ├── settings.py              # Main settings file
│   │   ├── urls.py                  # URL configuration
│   │   ├── authentication.py        # Custom authentication
│   │   └── cors_middleware.py       # CORS middleware
│   ├── accounts/                    # User management app
│   │   ├── models.py                # User, Role, StaffProfile, StudentProfile
│   │   └── migrations/              # Database migrations
│   ├── institutions/                # University/Faculty/Department management
│   ├── academics/                   # Academic sessions, courses, programs
│   ├── registration/                # Course registration system
│   ├── results/                     # Grade management and results
│   ├── core/                        # Core grading engine and utilities
│   │   ├── gpa_calculator.py        # GPA calculation logic
│   │   ├── grading_engine.py        # Grading algorithms
│   │   └── credit_unit_validator.py # Credit validation
│   ├── api/                         # REST API endpoints
│   │   ├── views.py                 # API view classes
│   │   ├── serializers.py           # Data serialization
│   │   ├── urls.py                  # API URL patterns
│   │   └── permissions.py           # Custom permissions
│   ├── static/                      # Static files (CSS, JS, images)
│   ├── templates/                   # Django templates
│   ├── manage.py                    # Django management script
│   ├── requirements.txt             # Python dependencies
│   ├── db.sqlite3                   # SQLite database (development)
│   └── venv/                        # Python virtual environment
├── frontend/                        # React frontend application
│   ├── frontend/
│   │   ├── public/                  # Static assets
│   │   │   ├── index.html           # Main HTML template
│   │   │   ├── manifest.json        # PWA manifest
│   │   │   ├── slughub.png          # Application logo
│   │   │   └── favicon.ico          # Favicon
│   │   ├── src/
│   │   │   ├── components/          # Reusable React components
│   │   │   │   ├── Header.js        # Application header
│   │   │   │   ├── Sidebar.js       # Navigation sidebar
│   │   │   │   ├── DataTable.js     # Data display component
│   │   │   │   └── ErrorAlert.js    # Error display
│   │   │   ├── pages/               # Page components
│   │   │   │   ├── auth/            # Authentication pages
│   │   │   │   │   ├── LoginPage.js
│   │   │   │   │   ├── RegisterPage.js
│   │   │   │   │   └── ResetPasswordPage.js
│   │   │   │   ├── admin/           # Admin dashboard pages
│   │   │   │   ├── student/         # Student dashboard pages
│   │   │   │   ├── lecturer/        # Lecturer dashboard pages
│   │   │   │   ├── hod/             # HOD dashboard pages
│   │   │   │   ├── dean/            # Dean dashboard pages
│   │   │   │   └── exam-officer/    # Exam officer pages
│   │   │   ├── layouts/             # Layout components
│   │   │   ├── services/            # API service functions
│   │   │   ├── store/               # State management
│   │   │   ├── hooks/               # Custom React hooks
│   │   │   ├── routes/              # Routing configuration
│   │   │   ├── styles/              # CSS stylesheets
│   │   │   ├── constants/           # Application constants
│   │   │   └── utils/               # Utility functions
│   │   ├── package.json             # Node.js dependencies
│   │   └── README.md                # Frontend documentation
├── docs/                            # Documentation (if exists)
├── .gitignore                       # Git ignore rules
└── README.md                        # This file
```

## 📋 Prerequisites

Before running this application, ensure you have the following installed:

### System Requirements
- **Python**: 3.8 or higher
- **Node.js**: 16.x or higher
- **npm**: 7.x or higher (comes with Node.js)
- **Git**: For version control

### Python Dependencies
- Django 6.0.4
- Django REST Framework
- djangorestframework-simplejwt
- openpyxl
- Other dependencies listed in `backend/requirements.txt`

### Node.js Dependencies
- React 19.2.5
- React Router DOM
- Axios
- Other dependencies listed in `frontend/frontend/package.json`

## 🚀 Installation

### 1. Clone the Repository
```bash
git clone https://github.com/konneh-hub/SLUGHUB.git
cd SLUGHUB
```

### 2. Backend Setup

#### Create Virtual Environment
```bash
cd backend
python -m venv venv
```

#### Activate Virtual Environment
**Windows:**
```bash
venv\Scripts\activate
```

**Linux/Mac:**
```bash
source venv/bin/activate
```

#### Install Python Dependencies
```bash
pip install -r requirements.txt
```

#### Run Database Migrations
```bash
python manage.py migrate
```

#### Create Superuser (Optional)
```bash
python manage.py createsuperuser
```

### 3. Frontend Setup
```bash
cd ../frontend/frontend
npm install
```

## ⚙️ Configuration

### Environment Variables

Create a `.env` file in the backend directory:

```bash
# Django Settings
DEBUG=True
SECRET_KEY=your-secret-key-here
DATABASE_URL=sqlite:///db.sqlite3

# Email Settings (for password reset)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# Frontend API Configuration
REACT_APP_API_URL=http://localhost:8000/api
```

### Database Configuration

The application uses SQLite by default for development. For production, configure PostgreSQL:

```python
# backend/config/settings.py
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'slughub_db',
        'USER': 'your_db_user',
        'PASSWORD': 'your_db_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

## ▶️ Running the Application

### Development Mode

#### Start Backend Server
```bash
cd backend
python manage.py runserver 8000
```
Backend will be available at: http://localhost:8000

#### Start Frontend Server
```bash
cd frontend/frontend
npm start
```
Frontend will be available at: http://localhost:3000

### Production Build

#### Build Frontend
```bash
cd frontend/frontend
npm run build
```

#### Serve Frontend with Backend
Configure your web server (Nginx/Apache) to serve the built files from `frontend/frontend/build/` and proxy API requests to the Django backend.

## 📚 API Documentation

The API documentation is automatically generated by Django REST Framework and available at:
- **Browsable API**: http://localhost:8000/api/
- **API Schema**: http://localhost:8000/api/schema/

### Authentication Endpoints
- `POST /api/register/` - User registration
- `POST /api/token/` - User login (returns access & refresh tokens)
- `POST /api/token/refresh/` - Refresh access token
- `POST /api/password-reset/` - Password reset request

### Main API Endpoints
- `/api/users/` - User management
- `/api/students/` - Student profiles
- `/api/courses/` - Course management
- `/api/course-results/` - Grade management
- `/api/semesters/` - Academic session management
- `/api/dashboard/` - Dashboard data for different user roles

## 👥 User Roles & Permissions

### 1. System Admin
- Full system access
- User management
- System configuration
- Security monitoring

### 2. University Admin
- Institution-level management
- Staff and student oversight
- Academic policy configuration

### 3. Exam Officer
- Examination coordination
- Results processing and validation
- Academic record management
- Transcript generation

### 4. Dean
- Faculty-level oversight
- Program management
- Academic standards enforcement
- Staff performance monitoring

### 5. HOD (Head of Department)
- Department-level management
- Course coordination
- Lecturer supervision
- Departmental reporting

### 6. Lecturer
- Course teaching
- Grade submission
- Student assessment
- Communication with students

### 7. Student
- Course registration
- Grade viewing
- Academic record access
- Profile management

## 🗄️ Database Schema

### Core Models
- **User**: Extended Django User model with roles
- **StudentProfile**: Student-specific information
- **StaffProfile**: Staff-specific information
- **University**: Institution information
- **Faculty**: Academic faculty
- **Department**: Academic department
- **Program**: Academic program
- **Course**: Individual courses
- **CourseResult**: Student grades for courses
- **SemesterResult**: Aggregated semester results

### Key Relationships
- User → StudentProfile/StaffProfile (OneToOne)
- University → Faculty → Department → Program → Course
- Student → CourseRegistration → CourseResult

## 🧪 Testing

### Backend Testing
```bash
cd backend
python manage.py test
```

### Frontend Testing
```bash
cd frontend/frontend
npm test
```

### API Testing
Use tools like Postman or curl to test API endpoints:
```bash
# Login example
curl -X POST http://localhost:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"testpass"}'
```

## 🚀 Deployment

### Docker Deployment (Recommended)
```dockerfile
# Dockerfile for backend
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
RUN python manage.py collectstatic --noinput
EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
```

### Production Checklist
- [ ] Set `DEBUG=False` in settings
- [ ] Configure production database (PostgreSQL)
- [ ] Set up proper logging
- [ ] Configure static file serving
- [ ] Set up HTTPS/SSL certificates
- [ ] Configure email settings
- [ ] Set up backup procedures
- [ ] Configure monitoring and alerts

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Commit your changes: `git commit -m 'Add some feature'`
4. Push to the branch: `git push origin feature/your-feature-name`
5. Open a Pull Request

### Development Guidelines
- Follow PEP 8 for Python code
- Use ESLint configuration for JavaScript/React
- Write tests for new features
- Update documentation for API changes
- Ensure all tests pass before submitting PR

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 📞 Support

For support and questions:
- Create an issue on GitHub
- Contact the development team
- Check the documentation in the `docs/` directory

## 🔄 Version History

### v1.0.0 (Current)
- Complete authentication system with JWT
- Role-based access control
- Comprehensive grading system
- Multi-institutional support
- React frontend with responsive design
- RESTful API with Django REST Framework

---

**SLUGHUB** - Empowering Academic Excellence Through Technology 🎓