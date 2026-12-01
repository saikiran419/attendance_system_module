# Student Attendance Management System

React (Vite) frontend · Django REST Framework backend · Django Channels WebSockets · PostgreSQL

```
attendance_backend/   Django project (config, accounts, teachers, students, attendance, notifications, reports)
attendance_frontend/  React app (Vite, Tailwind, Axios, React Router, Recharts, Lucide)
```

## 1. Backend setup

Requires Python 3.11+ and PostgreSQL 14+.

```bash
cd attendance_backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # then set POSTGRES_PASSWORD and DJANGO_SECRET_KEY

createdb attendance_db                                 # or create it in pgAdmin

python manage.py makemigrations accounts teachers students attendance notifications
python manage.py migrate
python manage.py runserver                             # or: daphne -p 8000 config.asgi:application
```

Because `daphne` is in `INSTALLED_APPS`, `runserver` runs under Daphne and serves the `/ws/attendance/` WebSocket as well. If you ever remove `daphne` from `INSTALLED_APPS`, start the server with `daphne -p 8000 config.asgi:application` instead.

Run the tests:

```bash
python manage.py test attendance
```

API docs (Swagger UI): http://localhost:8000/api/docs/ · OpenAPI schema: `/api/schema/`

## 2. Frontend setup

Requires Node.js 18+.

```bash
cd attendance_frontend
npm install
npm run dev                                            # http://localhost:5173
```

The Vite dev server proxies `/api` and `/ws` to `http://localhost:8000`, so no CORS setup is needed in development.

## 3. Default logins
Accounts are created explicitly through Django Admin or the management APIs. Administrators supply the password, which Django hashes with its configured password hasher.

Every teacher and student account is created with `must_change_password = True`, so each user is taken to the change-password page on first login.

## 4. Business rules (where they live)

| Rule | Implementation |
|------|----------------|
| Teachers see only assigned classes | `teachers/permissions.py`, `class_ids()` scoping in every teacher view; other IDs return 404 |
| Students see only their own data | `students/views.py` (`get_student`), `notifications/views.py` (scoped queryset) |
| One record per student per day | `UniqueConstraint(student, attendance_date)` + pre-check in `submit_attendance` |
| Bulk submission is atomic | `@transaction.atomic` in `attendance/services.py` |
| Corrections are audited | `correct_attendance()` writes `AttendanceAudit`; `reason` is required |
| Absent creates a notification | `attendance_status_changed` signal → `notifications/signals.py` |
| Absent → Present sends a correction notice | same signal receiver |
| Unmarked days are never absences | percentage = present / (present + absent) in `summary_for_students()` |
| Real-time updates | `attendance/realtime.py` pushes after commit; `attendance/consumers.py` handles WebSockets |
| WebSocket authentication | `accounts/ws_auth.py`: JWT in `?token=`; teachers join their class groups, students join their own group |
| Forced password change | `accounts/permissions.py::PasswordChangeNotRequired` (default permission) |
| Passwords hashed, never plain text | `set_password()` everywhere; the default password lives only in settings/env |

## 5. Key endpoints

- Auth: `POST /api/auth/login/` (body: `username`, `password`, optional `role`), `POST /api/auth/token/refresh/`, `POST /api/auth/logout/`, `POST /api/auth/change-password/`, `GET /api/auth/profile/`
- Teacher: `GET /api/teacher/dashboard/`, `/classes/`, `/students/` (filters: `search`, `class_id`, `section`, `status`, `date`), `/students/{id}/`, `/attendance/`, `POST /attendance/submit/`, `PATCH /attendance/{id}/` (correction), `/attendance/summary/`, `/attendance/live/?class_id=`, `/reports/export/?type=&format=csv|xlsx`
- Student: `GET /api/student/dashboard/`, `/profile/`, `/attendance/` (filters), `/attendance/summary/`, `/attendance/monthly/?year=&month=`, `/attendance/today/`
- Student management (teacher): `GET/POST /api/students/`, `GET/PUT/DELETE /api/students/{id}/` (delete is a soft deactivate)
- Notifications: `GET /api/notifications/`, `/unread-count/`, `PATCH /{id}/read/`, `POST /mark-all-read/`
- WebSocket: `ws://localhost:8000/ws/attendance/?token=<access token>`

Error responses share one shape: `{"success": false, "error": {"code", "message", "details"}}`.

## 6. Environment variables

See `attendance_backend/.env.example` (database, `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, JWT lifetimes). For production set `DJANGO_DEBUG=False`, use a long random secret key, and serve over HTTPS.

## 7. Production notes

- The channel layer is in-memory, which works for one process only. For multiple workers, switch `CHANNEL_LAYERS` to `channels_redis` and run Redis.
- Run `python manage.py collectstatic` and serve `/static/` and `/media/` through your web server.
- Add rate limits, backups and monitoring for PostgreSQL according to your deployment.
