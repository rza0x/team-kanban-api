# Team Kanban API

A backend API for a Kanban-style task and project management platform, built with **Django**, **Django REST Framework**, **JWT authentication**, and **Celery + Redis** for asynchronous notifications.

It is designed as a portfolio / resume project to demonstrate:

- Clean API design
- Authentication and authorization
- Nested serializers and relational models
- Async background processing
- API documentation with OpenAPI / Swagger
- Automated tests

---

## Features

- **User authentication**
  - Custom User model
  - JWT authentication (`access` / `refresh` tokens)
  - `/api/auth/register/`, `/api/auth/token/`, `/api/auth/token/refresh/`, `/api/auth/me/`

- **Teams & Projects**
  - Users can own teams and be members of multiple teams
  - Projects belong to teams
  - Only team members/owners can access a team's projects

- **Kanban board**
  - `BoardColumn` model (e.g. TODO / In Progress / Done)
  - `Task` model with:
    - Priority (low / medium / high)
    - Due date
    - Assignee
    - Created by
    - Completed flag

- **Comments & Activity log**
  - Comments on tasks
  - ActivityLog for:
    - Task created
    - Task updated
    - Task moved between columns
    - Comment added

- **Filtering & search**
  - Filter tasks by project, column, priority, assignee, completion
  - Search tasks by title and description
  - Ordering by created_at, updated_at, due_date, priority

- **Async processing (Celery + Redis)**
  - Email notification when a task is assigned or reassigned
  - Daily job to check overdue tasks and notify assignees

- **API documentation**
  - OpenAPI 3 schema with **drf-spectacular**
  - Swagger UI (`/api/docs/`)
  - ReDoc UI (`/api/redoc/`)

- **Tests**
  - API tests for auth (register, login, profile)
  - API tests for core Kanban flow (teams, projects, columns, tasks, activity log)

---

## Tech Stack

- Python 3.x
- Django
- Django REST Framework
- djangorestframework-simplejwt
- django-filter
- drf-spectacular (+ sidecar)
- Celery
- Redis (via Docker)
- PostgreSQL or SQLite (development default is SQLite)

---

## Project Structure (simplified)

.
├─ core/
│   ├─ settings.py
│   ├─ urls.py
│   ├─ celery.py
│   └─ __init__.py
├─ accounts/
│   ├─ models.py        # Custom User model
│   ├─ serializers.py   # User, Register, Token serializers
│   ├─ views.py         # Auth endpoints
│   ├─ urls.py
│   └─ tests.py         # Auth API tests
├─ projects/
│   ├─ models.py        # Team, Project, BoardColumn, Task, Comment, ActivityLog
│   ├─ serializers.py   # Nested serializers for board and tasks
│   ├─ views.py         # ViewSets for main API
│   ├─ urls.py
│   ├─ tasks.py         # Celery tasks (emails, overdue checks)
│   └─ tests.py         # Kanban flow API tests
└─ manage.py

---

## Getting Started

### 1. Clone the repository

$ git clone https://github.com/rza0x/team-kanban-api.git
$ cd team-kanban-api

### 2. Create and activate a virtual environment (Windows)

$ python -m venv venv
$ venv\Scripts\activate

(on Linux/macOS:)

$ python3 -m venv venv
$ source venv/bin/activate

### 3. Install dependencies

$ pip install -r requirements.txt

### 4. Apply migrations and create a superuser

$ python manage.py migrate
$ python manage.py createsuperuser

---

## Running Redis with Docker

This project uses Redis as the Celery broker and result backend.

Run Redis in Docker:

$ docker run -p 6379:6379 redis

You can verify it is running with:

$ docker ps

---

## Running the Application

Open three terminals (with the virtualenv activated in each).

### 1. Django development server

$ python manage.py runserver

The app will be available at:

http://127.0.0.1:8000/

### 2. Celery worker

$ celery -A core worker -l info

### 3. Celery beat (for scheduled tasks)

$ celery -A core beat -l info

---

## API Overview

### Authentication

Base path: `/api/auth/`

- POST `/api/auth/register/`  
  Register a new user.

- POST `/api/auth/token/`  
  Obtain `access` and `refresh` JWT tokens.

- POST `/api/auth/token/refresh/`  
  Refresh the access token.

- GET `/api/auth/me/`  
  Get the current authenticated user's profile.

### Kanban API

Base path: `/api/`

- GET `/api/teams/`  
  List teams the user owns or is a member of.

- POST `/api/teams/`  
  Create a new team (the creator becomes owner and member).

- GET `/api/projects/` / POST `/api/projects/`  
  List or create projects belonging to the user's teams.

- GET `/api/projects/{id}/`  
  Retrieve a project with its columns and tasks (nested board view).

- GET `/api/columns/` / POST `/api/columns/`  
  Manage board columns (e.g. TODO, In Progress, Done).

- GET `/api/tasks/` / POST `/api/tasks/`  
  Manage tasks.

- POST `/api/tasks/{id}/complete/`  
  Custom action: mark a task as completed.

- GET `/api/comments/` / POST `/api/comments/`  
  Manage comments on tasks.

- GET `/api/activity-logs/`  
  Read-only view of activity logs.  
  Optional filter: `?project={project_id}`

### Task filtering / search / ordering

`GET /api/tasks/` supports:

- Filters:
  - `project`
  - `column`
  - `priority`
  - `assignee`
  - `is_completed`

Example:

GET /api/tasks/?project=1&priority=high&is_completed=false

- Search:

GET /api/tasks/?search=backend

- Ordering:

GET /api/tasks/?ordering=-due_date

---

## API Documentation (OpenAPI / Swagger)

The project uses **drf-spectacular** to generate an OpenAPI 3 schema and serve interactive documentation.

- OpenAPI schema (JSON):  
  GET `/api/schema/`

- Swagger UI:  
  GET `/api/docs/`

- ReDoc UI:  
  GET `/api/redoc/`

In Swagger UI, you can click the **Authorize** button and enter:

Bearer <your-access-token>

to authenticate all protected endpoints.

---

## Asynchronous Tasks (Celery + Redis)

Celery is configured with Redis as the broker and result backend.

### Email on task assignment

In `projects.tasks.send_task_assigned_email`:

- Triggered when a task is created with an assignee.
- Triggered when a task is updated and the assignee changes.
- Sends an email (console backend in development) to the assignee with task details.

### Daily overdue task check

In `projects.tasks.check_overdue_tasks`:

- Scheduled by Celery beat (daily at 00:00).
- Finds tasks where:
  - `due_date < now`
  - `is_completed == False`
- Sends an email to the assignee (if available).
- Creates an `ActivityLog` entry: `"Task '<title>' is overdue."`

In development, emails are printed to the Django console because of:

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

---

## Running Tests

The project includes API tests for authentication and core Kanban flow.

Run all tests with:

$ python manage.py test

You can add a screenshot of the test output (all green) to this README or your GitHub repo to showcase test coverage.

---

## Possible Improvements / Roadmap

Some ideas for future improvements:

- WebSocket support (Django Channels) for real-time board updates
- Soft-delete for tasks and projects
- Multi-tenant / organization-based isolation
- Role-based permissions inside teams (admin / member / read-only)
- Production-ready email backend and environment-based settings
- Docker Compose for running Django + Redis + Celery + Celery beat together
