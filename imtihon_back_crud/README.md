# Imtihon Back CRUD - Educational Management System API

## Overview

Imtihon Back CRUD is a comprehensive Django REST Framework-based microservice that serves as the core backend for an educational management and exam monitoring system. It provides complete CRUD operations for managing universities, students, professors, courses, assignments, exams, and exam monitoring evidence.

## Key Features

- **Multi-tenant University System**: Support for multiple universities with isolated data
- **User Management**: Role-based access for students, professors, and university administrators
- **Course Management**: Complete LMS functionality with courses, sections, lessons, and attachments
- **Assignment & Exam System**: Create and manage various types of assessments (homework, exams, projects, quizzes)
- **Question Bank**: Multiple choice questions with automatic grading
- **Student Progress Tracking**: Monitor course completion and assignment submissions
- **Exam Session Management**: Real-time exam monitoring with session tracking
- **Cheating Detection Integration**: Evidence collection and storage from AI monitoring service
- **Timetable Management**: Scheduling for both students and professors
- **Notifications System**: Real-time notifications for users
- **Statistics & Analytics**: Comprehensive reporting for student performance
- **JWT Authentication**: Secure token-based authentication with refresh tokens
- **API Documentation**: Auto-generated Swagger/OpenAPI documentation
- **Admin Dashboard**: Modern admin interface using Django Unfold

## Technology Stack

### Core Framework
- **Django 5.2.4** - High-level Python web framework
- **Django REST Framework 3.16.0** - Powerful toolkit for building Web APIs
- **Python 3.12** - Programming language

### Authentication & Security
- **djangorestframework-simplejwt 5.5.0** - JWT authentication
- **PyJWT 1.7.1** - JSON Web Token implementation
- **django-cors-headers** - Cross-Origin Resource Sharing (CORS) handling

### Database
- **PostgreSQL** - Primary database (production)
- **SQLite3** - Development database
- **psycopg2-binary** - PostgreSQL adapter

### API Documentation
- **drf-yasg 1.21.10** - Swagger/OpenAPI schema generation

### Admin Interface
- **django-unfold 0.62.0** - Modern admin interface

### Server
- **Gunicorn 23.0.0** - WSGI HTTP server

### Other Key Dependencies
- **Pillow 11.3.0** - Image processing
- **django-filter** - Filtering support for querysets
- **django-cleanup 9.0.0** - Automatic file cleanup
- **requests 2.32.4** - HTTP library for external API calls
- **inflection 0.5.1** - String transformation utilities

## System Architecture

```
┌─────────────────────────────────────────┐
│         NGINX Reverse Proxy             │
│         (Port 80)                       │
└──────────────┬──────────────────────────┘
               │
               ├──────────────┐
               │              │
               ▼              ▼
    ┌─────────────────┐  ┌──────────────┐
    │  Django CRUD    │  │  FastAPI AI  │
    │  (Port 8000)    │  │  (Port 8001) │
    └────────┬────────┘  └──────────────┘
             │
             ▼
    ┌─────────────────┐
    │   PostgreSQL    │
    │   (SQLite dev)  │
    └─────────────────┘
```

## Directory Structure

```
imtihon_back_crud/
├── manage.py                        # Django management script
├── requirements.txt                 # Python dependencies
├── Dockerfile                       # Container configuration
├── check_and_create_admin.py       # Auto-create admin user
├── create_test_data.py             # Test data generation
│
├── core/                            # Project configuration
│   ├── settings.py                 # Django settings
│   ├── urls.py                     # Main URL configuration
│   ├── permissions.py              # Custom permission classes
│   ├── middleware.py               # Custom middleware
│   ├── schema_urls.py              # API documentation URLs
│   └── unfold_config.py            # Admin interface config
│
├── accounts/                        # Authentication & user management
│   ├── models/
│   │   ├── service_keys.py         # API keys for service-to-service auth
│   │   └── university_settings.py  # University-specific settings
│   ├── views.py                    # Registration, login, external auth
│   ├── serializers.py              # User serializers
│   ├── urls.py                     # Auth endpoints
│   └── management/commands/        # Custom management commands
│
├── university/                      # University structure management
│   ├── models/
│   │   ├── university.py           # University model
│   │   └── university_parts.py     # Faculty, Department, Group models
│   ├── views.py                    # University CRUD operations
│   ├── serializers.py              # University serializers
│   └── urls.py                     # University endpoints
│
├── students/                        # Student management
│   ├── models/
│   │   ├── student.py              # Student profile
│   │   ├── timetable.py            # Student schedules
│   │   ├── student_course.py       # Course enrollment & progress
│   │   └── student_session.py      # Exam sessions & evidence
│   ├── views.py                    # Student operations
│   ├── serializers.py              # Student serializers
│   └── urls.py                     # Student endpoints
│
├── professors/                      # Professor management
│   ├── models/
│   │   └── professor.py            # Professor profile & subjects
│   ├── views.py                    # Professor operations
│   ├── serializers.py              # Professor serializers
│   └── urls.py                     # Professor endpoints
│
├── course/                          # Course & LMS management
│   ├── models/
│   │   └── course.py               # Course, Section, Lesson, Attachments
│   ├── views.py                    # Course CRUD operations
│   ├── serializers.py              # Course serializers
│   └── urls.py                     # Course endpoints
│
├── assignments/                     # Assignment & exam management
│   ├── models/
│   │   ├── assignments.py          # Assignments & groups
│   │   └── question.py             # Questions & choices
│   ├── views.py                    # Assignment operations
│   ├── serializers.py              # Assignment serializers
│   ├── filters.py                  # Query filters
│   └── urls.py                     # Assignment endpoints
│
├── statistic/                       # Analytics & reporting
│   ├── views.py                    # Statistics endpoints
│   ├── serializers/                # Statistics serializers
│   └── urls.py                     # Statistics endpoints
│
├── notifications/                   # Notification system
│   ├── models.py                   # Notification model
│   ├── views.py                    # Notification operations
│   ├── serializers.py              # Notification serializers
│   └── urls.py                     # Notification endpoints
│
├── media/                           # User uploaded files
└── static/                          # Static files (CSS, JS, images)
```

## Installation

### Prerequisites

- Python 3.12+
- PostgreSQL (production) or SQLite (development)
- Docker & Docker Compose (for containerized deployment)

### Local Development Setup

1. **Navigate to the project directory**
```bash
cd imtihon_back_crud
```

2. **Create virtual environment**
```bash
python -m venv venv
venv\Scripts\activate  # On Windows
# source venv/bin/activate  # On Linux/Mac
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment variables**
Create a `.env` file or set environment variables:
```env
DEBUG=1
SECRET_KEY=your-secret-key-here
DB_HOST=localhost
DB_PORT=5432
DB_NAME=imtihon_db
DB_USER=postgres
DB_PASSWORD=your_password

# Initial admin credentials (auto-created on first migration)
INITIAL_ADMIN_USERNAME=admin
INITIAL_ADMIN_EMAIL=admin@example.com
INITIAL_ADMIN_PASSWORD=admin123
```

5. **Run database migrations**
```bash
python manage.py migrate
```

6. **Create superuser (if not auto-created)**
```bash
python manage.py createsuperuser
```

7. **Create test data (optional)**
```bash
python create_test_data.py
```

8. **Collect static files**
```bash
python manage.py collectstatic --noinput
```

9. **Run development server**
```bash
python manage.py runserver 0.0.0.0:8000
```

### Docker Deployment

Build and run with Docker Compose (from project root):
```bash
docker-compose up --build
```

The service will be available at `http://localhost:8000`

## API Documentation

### Interactive API Documentation

Access auto-generated Swagger documentation:
- **Swagger UI**: `http://localhost:8000/imtihon/crud/docs/swagger/`
- **ReDoc**: `http://localhost:8000/imtihon/crud/docs/redoc/`
- **JSON Schema**: `http://localhost:8000/imtihon/crud/docs/swagger.json`
- **YAML Schema**: `http://localhost:8000/imtihon/crud/docs/swagger.yaml`

### Admin Interface

Access Django admin at:
- **Admin Dashboard**: `http://localhost:8000/imtihon/crud/admin/`

Default credentials (if auto-created):
- Username: `admin`
- Password: `admin123`

## API Endpoints Overview

### Base URL
All endpoints are prefixed with `/imtihon/crud/api/`

### Authentication Endpoints (`/auth/`)

#### Register University
```http
POST /auth/register/university/
```
Register a new university with admin account.

**Request Body:**
```json
{
  "university_name": "Harvard University",
  "location": "Cambridge, MA",
  "email": "admin@harvard.edu",
  "password": "secure_password",
  "confirm_password": "secure_password"
}
```

#### Register Student
```http
POST /auth/register/student/
```
Register a new student account.

**Request Body:**
```json
{
  "student_id": "STU001",
  "full_name": "John Doe",
  "email": "john@example.com",
  "password": "secure_password",
  "group_id": 1,
  "university_id": 1
}
```

#### Register Professor
```http
POST /auth/register/professor/
```
Register a new professor account.

#### Login
```http
POST /auth/login/
```
Login with email and password.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "password123"
}
```

**Response:**
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "role": "student"
  }
}
```

#### External Login (SSO)
```http
POST /auth/external-login/
```
Login using external authentication system.

#### Token Refresh
```http
POST /auth/token/refresh/
```
Refresh access token using refresh token.

### University Endpoints (`/university/`)

#### List Universities
```http
GET /university/
```

#### Create University
```http
POST /university/
```

#### Get University Details
```http
GET /university/{id}/
```

#### Update University
```http
PUT /university/{id}/
PATCH /university/{id}/
```

#### Delete University
```http
DELETE /university/{id}/
```

#### Get University Statistics
```http
GET /university/{id}/statistics/
```

#### Faculty Management
```http
GET /university/faculties/
GET /university/faculties/{id}/
```

#### Department Management
```http
GET /university/departments/
GET /university/departments/{id}/
GET /university/departments/{id}/groups/
```

#### Group Management
```http
GET /university/groups/
GET /university/groups/{id}/
```

### Student Endpoints (`/students/`)

#### Get My Profile
```http
GET /students/profile/
```
Get authenticated student's profile.

#### Update My Profile
```http
PATCH /students/profile/
```

#### Get My Courses
```http
GET /students/courses/
```
List all enrolled courses with progress.

#### Enroll in Course
```http
POST /students/courses/enroll/
```

**Request Body:**
```json
{
  "course_id": 1
}
```

#### Get Course Progress
```http
GET /students/courses/{course_id}/progress/
```

#### Update Lesson Progress
```http
POST /students/courses/progress/
```

**Request Body:**
```json
{
  "lesson_id": 1,
  "completed": true
}
```

#### Get My Timetable
```http
GET /students/timetable/
```

#### Get My Exam Sessions
```http
GET /students/sessions/
```

#### Start Exam Session
```http
POST /students/sessions/start/
```

**Request Body:**
```json
{
  "assignment_id": 1
}
```

**Response:**
```json
{
  "session_id": 123,
  "assignment": {...},
  "start_time": "2025-01-15T10:00:00Z",
  "questions": [...]
}
```

#### Submit Answer
```http
POST /students/sessions/{session_id}/submit-answer/
```

**Request Body:**
```json
{
  "question_id": 1,
  "selected_choice_id": 3
}
```

#### Finish Session
```http
POST /students/sessions/{session_id}/finish/
```

#### Upload Cheating Evidence (Service-to-Service)
```http
POST /students/evidence/
```
**Authentication**: Requires `X-API-KEY` header

**Request (multipart/form-data):**
```
evidence_file: [image file]
type: "device" | "multiple_people"
session: 123
```

#### Liveness Check (Service-to-Service)
```http
POST /students/evidence/live-check/
```
**Authentication**: Requires `X-API-KEY` header

**Request Body:**
```json
{
  "session_id": 123,
  "is_live": false
}
```

### Professor Endpoints (`/professors/`)

#### Get My Profile
```http
GET /professors/profile/
```

#### Get My Schedule
```http
GET /professors/get-schedule/
```

#### Get My Courses
```http
GET /professors/my-courses/
```

#### Get Active Exam Sessions
```http
GET /professors/active-sessions/
```

#### Get Session Details
```http
GET /professors/sessions/{session_id}/
```

#### Get Student Evidence
```http
GET /professors/sessions/{session_id}/evidence/
```

### Course Endpoints (`/course/`)

#### List Courses
```http
GET /course/
```

**Query Parameters:**
- `university`: Filter by university ID
- `professor`: Filter by professor ID
- `search`: Search in title/description

#### Create Course
```http
POST /course/
```

**Request Body:**
```json
{
  "title": "Introduction to Python",
  "description": "Learn Python programming",
  "university": 1,
  "professor": 1,
  "thumbnail": [file],
  "is_published": true
}
```

#### Get Course Details
```http
GET /course/{id}/
```

#### Update Course
```http
PUT /course/{id}/
PATCH /course/{id}/
```

#### Delete Course
```http
DELETE /course/{id}/
```

#### Course Statistics
```http
GET /course/{id}/statistics/
```

#### Section Management
```http
GET /course/sections/
POST /course/sections/
GET /course/sections/{id}/
PUT /course/sections/{id}/
DELETE /course/sections/{id}/
```

#### Lesson Management
```http
GET /course/lessons/
POST /course/lessons/
GET /course/lessons/{id}/
PUT /course/lessons/{id}/
DELETE /course/lessons/{id}/
```

#### Attachment Management
```http
GET /course/attachments/
POST /course/attachments/
DELETE /course/attachments/{id}/
```

### Assignment Endpoints (`/assignments/`)

#### List Assignments
```http
GET /assignments/
```

**Query Parameters:**
- `type`: Filter by type (homework, exam, project, quiz)
- `professor`: Filter by professor ID
- `course`: Filter by course ID
- `is_published`: Filter by publication status

#### Create Assignment
```http
POST /assignments/
```

**Request Body:**
```json
{
  "title": "Midterm Exam",
  "description": "Python programming midterm",
  "type": "exam",
  "professor": 1,
  "course": 1,
  "duration_minutes": 90,
  "total_points": 100,
  "is_published": true,
  "start_date": "2025-01-20T09:00:00Z",
  "end_date": "2025-01-20T10:30:00Z"
}
```

#### Get Assignment Details
```http
GET /assignments/{id}/
```

#### Update Assignment
```http
PUT /assignments/{id}/
PATCH /assignments/{id}/
```

#### Delete Assignment
```http
DELETE /assignments/{id}/
```

#### Bulk Create Questions
```http
POST /assignments/{id}/bulk-questions/
```

**Request Body:**
```json
{
  "questions": [
    {
      "question_text": "What is Python?",
      "question_type": "multiple_choice",
      "points": 10,
      "choices": [
        {"choice_text": "A programming language", "is_correct": true},
        {"choice_text": "A snake", "is_correct": false}
      ]
    }
  ]
}
```

#### Assignment Groups
```http
GET /assignments/groups/
POST /assignments/groups/
GET /assignments/groups/{id}/
PUT /assignments/groups/{id}/
DELETE /assignments/groups/{id}/
```

#### Question Management
```http
GET /assignments/questions/
POST /assignments/questions/
GET /assignments/questions/{id}/
PUT /assignments/questions/{id}/
DELETE /assignments/questions/{id}/
```

**Query Parameters:**
- `assignment`: Filter by assignment ID
- `question_type`: Filter by type

#### Question Choice Management
```http
GET /assignments/choices/
POST /assignments/choices/
GET /assignments/choices/{id}/
PUT /assignments/choices/{id}/
DELETE /assignments/choices/{id}/
```

### Statistics Endpoints (`/statistics/`)

#### University Statistics
```http
GET /statistics/university/{id}/
```

#### Student Performance
```http
GET /statistics/student/{id}/
```

#### Course Analytics
```http
GET /statistics/course/{id}/
```

#### Professor Statistics
```http
GET /statistics/professor/{id}/
```

### Notification Endpoints (`/notifications/`)

#### List My Notifications
```http
GET /notifications/
```

#### Mark as Read
```http
POST /notifications/{id}/mark-read/
```

#### Mark All as Read
```http
POST /notifications/mark-all-read/
```

## Authentication

### JWT Token Authentication

All authenticated endpoints require a JWT token in the Authorization header:

```http
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
```

### Service-to-Service Authentication

Inter-service API calls use API Key authentication:

```http
X-API-KEY: 52953885efcce046770bc5c576bab385763641cfb9c9ae1b8509111394106998
```

## Database Models

### Core Models

#### User Model (Django Default)
- Base user model extended with custom fields
- Email as username
- Role-based access control

#### University Model
- name, location, contact info
- logo, website
- Relationship: One-to-Many with Faculty

#### Faculty Model
- name, university
- Relationship: One-to-Many with Department

#### Department Model
- name, faculty
- Relationship: One-to-Many with Group

#### Group Model
- name, department, course_year
- Relationship: Many-to-Many with Student

### User Profile Models

#### StudentProfileModel
- student_id (unique)
- full_name, email, phone
- date_of_birth, address
- group (ForeignKey)
- university (ForeignKey)
- profile_picture
- face_embedding (for AI recognition)

#### ProfessorProfileModel
- professor_id (unique)
- full_name, email, phone
- department (ForeignKey)
- university (ForeignKey)
- specialization
- profile_picture

### Course Models

#### CourseModel
- title, description
- professor (ForeignKey)
- university (ForeignKey)
- thumbnail, duration_weeks
- is_published, created_at

#### CourseSectionModel
- course (ForeignKey)
- title, description
- order, created_at

#### CourseLessonModel
- section (ForeignKey)
- title, content
- video_url, order
- duration_minutes
- created_at

#### CourseAttachmentsModel
- lesson (ForeignKey)
- file, file_type
- uploaded_at

### Assignment Models

#### AssignmentModel
- title, description
- type (homework, exam, project, quiz)
- professor (ForeignKey)
- course (ForeignKey)
- duration_minutes, total_points
- start_date, end_date
- is_published

#### AssignmentsGroupModel
- assignment (ForeignKey)
- group (ForeignKey)
- assigned_at

#### QuestionModel
- assignment (ForeignKey)
- question_text
- question_type (multiple_choice, true_false, essay)
- points, order
- created_at

#### QuestionChoiceModel
- question (ForeignKey)
- choice_text
- is_correct
- created_at

### Student Activity Models

#### StudentCourseModel
- student (ForeignKey)
- course (ForeignKey)
- enrolled_at
- completed, completion_date

#### StudentCourseProgressModel
- student (ForeignKey)
- lesson (ForeignKey)
- completed, completed_at
- time_spent_minutes

#### StudentSessionModel
- student (ForeignKey)
- assignment (ForeignKey)
- start_time, end_time
- score, total_points
- is_completed
- cheating_detected, is_live

#### StudentAnswerModel
- session (ForeignKey)
- question (ForeignKey)
- selected_choice (ForeignKey)
- submitted_at, is_correct

#### CheatingEvidenceModel
- session (ForeignKey)
- evidence_file (ImageField)
- type (device, multiple_people)
- detected_at

### Timetable Models

#### StudentTimetableModel
- group (ForeignKey)
- name, semester

#### StudentTimeTablesubjectModel
- timetable (ForeignKey)
- subject_name
- professor (ForeignKey)
- day_of_week
- start_time, end_time
- room

## Permissions System

### Built-in Permission Classes

#### IsUniversityOwnerOrReadOnly
- Allows read access to all authenticated users
- Write access only to university owners

#### IsProfessorOrReadOnly
- Allows read access to all authenticated users
- Write access only to professors

#### IsStudentOwnerOrReadOnly
- Students can only access/modify their own data
- Read-only for others

#### IsProfessorsGroupAssignmentOrReadOnly
- Professors can manage assignments for their groups
- Read-only for others

#### HasValidAPIKey
- Service-to-service authentication
- Used for AI service integration

## Configuration

### Environment Variables

```env
# Django Settings
DEBUG=1
SECRET_KEY=your-secret-key

# Database (PostgreSQL)
DB_HOST=localhost
DB_PORT=5432
DB_NAME=imtihon_db
DB_USER=postgres
DB_PASSWORD=your_password

# CORS Settings
CORS_ALLOWED_ORIGINS=http://localhost:3000,https://yourdomain.com

# Initial Admin
INITIAL_ADMIN_USERNAME=admin
INITIAL_ADMIN_EMAIL=admin@example.com
INITIAL_ADMIN_PASSWORD=admin123

# File Upload
MAX_UPLOAD_SIZE=10485760  # 10MB
```

### CORS Configuration

```python
# core/settings.py
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "https://imtihon.divspan.uz",
    "https://imtihonai.vercel.app",
]

CORS_ALLOW_CREDENTIALS = True
```

### JWT Settings

```python
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=1),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'ALGORITHM': 'HS256',
}
```

## Media Files

### Upload Directories

- `/media/student_profiles/` - Student profile pictures
- `/media/professor_profiles/` - Professor profile pictures
- `/media/course_thumbnails/` - Course thumbnail images
- `/media/course_attachments/` - Course lesson attachments
- `/media/cheating_evidence/` - Exam monitoring evidence
- `/media/university_logos/` - University logos

### File Cleanup

The system automatically cleans up orphaned files using `django-cleanup`.

## Testing

### Run Tests
```bash
python manage.py test
```

### Run Specific App Tests
```bash
python manage.py test students
python manage.py test assignments
```

### Create Test Data
```bash
python create_test_data.py
```

## Development

### Code Style
- Follow PEP 8 style guide
- Use Django best practices
- Document complex logic

### Database Migrations

**Create migration:**
```bash
python manage.py makemigrations
```

**Apply migrations:**
```bash
python manage.py migrate
```

**View migrations:**
```bash
python manage.py showmigrations
```

**Rollback migration:**
```bash
python manage.py migrate app_name migration_name
```

### Custom Management Commands

Create custom commands in `app/management/commands/`:

```bash
python manage.py your_custom_command
```

## Deployment

### Production Checklist

- [ ] Set `DEBUG=False`
- [ ] Use strong `SECRET_KEY`
- [ ] Configure PostgreSQL database
- [ ] Set up static file serving (nginx)
- [ ] Configure media file storage
- [ ] Set proper `ALLOWED_HOSTS`
- [ ] Enable HTTPS
- [ ] Set up backups
- [ ] Configure logging
- [ ] Use environment variables for secrets
- [ ] Set up monitoring

### Docker Production Deployment

```bash
docker-compose -f docker-compose.prod.yml up -d
```

### Collect Static Files
```bash
python manage.py collectstatic --noinput
```

### Run with Gunicorn
```bash
gunicorn core.wsgi:application --workers 4 --bind 0.0.0.0:8000
```

## Monitoring and Logging

### Logging Configuration

Logs are configured in `core/settings.py`:

- Console logging (development)
- File logging (production)
- Error tracking

### Performance Monitoring

Monitor using:
- Django Debug Toolbar (development)
- Application Performance Monitoring tools (production)
- Database query optimization

## API Rate Limiting

Configure rate limiting in production to prevent abuse:

```python
REST_FRAMEWORK = {
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle'
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',
        'user': '1000/hour'
    }
}
```

## Troubleshooting

### Common Issues

**1. Migration Conflicts**
```bash
python manage.py migrate --fake app_name migration_name
```

**2. Static Files Not Loading**
```bash
python manage.py collectstatic --clear
python manage.py collectstatic
```

**3. Database Connection Issues**
- Check PostgreSQL is running
- Verify credentials in environment variables
- Check firewall rules

**4. CORS Errors**
- Add frontend URL to `CORS_ALLOWED_ORIGINS`
- Ensure credentials are properly configured

**5. JWT Token Issues**
- Check token expiration
- Verify token format in Authorization header
- Ensure SECRET_KEY hasn't changed

## Security Best Practices

1. **Never commit secrets** - Use environment variables
2. **Use HTTPS** in production
3. **Validate user input** - Use Django forms/serializers
4. **Set proper permissions** - Use DRF permission classes
5. **Regular security updates** - Keep dependencies updated
6. **SQL injection protection** - Use Django ORM
7. **XSS protection** - Django templates auto-escape
8. **CSRF protection** - Enabled by default in Django

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Write/update tests
5. Run tests (`python manage.py test`)
6. Commit changes (`git commit -m 'Add amazing feature'`)
7. Push to branch (`git push origin feature/amazing-feature`)
8. Open Pull Request

## License

This project is proprietary software for educational institution management.

## Support

For issues and questions, please contact the development team.

## Changelog

### Version 1.0.0 (December 2025)
- Initial release
- Complete CRUD operations for all entities
- JWT authentication
- Exam monitoring integration
- Statistics and analytics
- Admin dashboard

---
