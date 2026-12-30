# CCTV Attendance System

A modular, role-protected CCTV face-recognition attendance system built with:
- **Backend:** FastAPI + SQLAlchemy 2.x + Alembic + PostgreSQL + JWT/RBAC + OpenCV (YuNet + SFace)
- **Frontend:** React 19 + TypeScript + Vite + React Router

## Project Structure

```text
cctv-attendance/
├── backend/                     # Single modular FastAPI backend & CCTV tracker
│   ├── alembic/                 # Database migrations
│   ├── models/                  # Bundled YuNet & SFace ONNX models + licenses
│   ├── scripts/                 # seed_admin, run_tracker, test_rtsp, detect_webcam, frames_to_video
│   ├── src/cctv_attendance/
│   │   ├── core/                # config, database, security (JWT/bcrypt/rate-limit), logging
│   │   ├── modules/
│   │   │   ├── auth/            # /api/v1/auth (login, me, admin register)
│   │   │   ├── users/           # /api/v1/users (ADMIN RBAC management)
│   │   │   ├── employees/       # /api/v1/employees (CRUD + face enrollment by UUID)
│   │   │   ├── attendance/      # /api/v1/attendance (date & today reads + mark_seen service)
│   │   │   ├── audit/           # /api/v1/audit (ADMIN audit log)
│   │   │   ├── face_engine/     # Thread-safe FaceEngine + safe UUID EmbeddingStore
│   │   │   └── health/          # /api/v1/health
│   │   ├── worker/tracker.py    # Multi-camera RTSP/webcam/video worker
│   │   └── main.py              # FastAPI app entrypoint
│   ├── tests/                   # Backend unit tests
│   └── .env.example
└── frontend/                    # React 19 + TypeScript dashboard
    ├── src/
    │   ├── components/          # Layout, Navbar, AttendanceTable, ErrorBanner, RoleBadge
    │   ├── context/             # AuthContext (session + hasRole)
    │   ├── pages/               # Login, Attendance, Employees, Enroll, Users, Unauthorized
    │   ├── routes/              # AppRoutes + ProtectedRoute (RBAC)
    │   ├── services/            # Typed API client with Bearer token & AbortSignal
    │   ├── styles/              # global.css
    │   ├── types/               # Shared TS interfaces
    │   ├── App.tsx
    │   └── main.tsx
    └── .env.example
```

## RBAC Roles
| Role | Permissions |
| --- | --- |
| `VIEWER` | View attendance records and employee directory |
| `HR` | Everything in `VIEWER` + create/update employees + enroll/clear face samples |
| `ADMIN` | Full access: manage users/roles, delete employees & biometric data, view audit logs |

## Local Setup (Windows PowerShell)

### 1. Create the PostgreSQL Database in pgAdmin
Create a database named **`Cctv-attendance`**.

### 2. Configure & Start Backend
```powershell
cd backend
python -m venv ..\.venv
..\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .

Copy-Item .env.example .env
# Edit backend/.env: set DB_PASSWORD, JWT_SECRET_KEY (32+ chars), SEED_ADMIN_EMAIL & SEED_ADMIN_PASSWORD
# Generate a strong JWT secret:
# python -c "import secrets; print(secrets.token_urlsafe(48))"

# Seed the initial ADMIN user (also creates tables if missing)
python scripts\seed_admin.py

# Run the API server
uvicorn cctv_attendance.main:app --reload --host 127.0.0.1 --port 8000
```

> **Optional Alembic migrations:** Once `backend/.env` points to `Cctv-attendance`, generate/apply migrations from `backend/`:
> ```powershell
> alembic revision --autogenerate -m "initial schema"
> alembic upgrade head
> ```

### 3. Run the CCTV / Webcam Attendance Tracker
```powershell
cd backend
# Configure CAMERA_SOURCES (0 for webcam, MP4 path, or rtsp:// URL) in backend/.env
python scripts\run_tracker.py
```

### 4. Configure & Start Frontend
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api` requests to `http://127.0.0.1:8000`.

## Running Checks & Tests
```powershell
# Backend unit tests
.\.venv\Scripts\python.exe -m unittest discover -s backend/tests -v

# Frontend typecheck, lint & production build
cd frontend
npm run typecheck
npm run lint
npm run build
```

## Docker Deployment (Production / Office Server)

1. Fill in `backend/.env` (set `DB_PASSWORD`, `JWT_SECRET_KEY`, `CAMERA_SOURCES`, `OFFICE_START_TIME`, `CORS_ORIGINS`, etc.).
2. Start PostgreSQL, FastAPI API, headless tracker, and Caddy reverse proxy:
   ```powershell
   $env:DB_PASSWORD="your_db_password"
   docker compose up -d --build
   docker compose exec api python scripts/seed_admin.py
   ```
3. Set `APP_DOMAIN=attendance.yourcompany.com` (or use `tls internal` in `deploy/Caddyfile` for internal LAN HTTPS).

## Security Notes
- **No unauthenticated endpoints** except `GET /api/v1/health` and `POST /api/v1/auth/login`.
- **Biometric privacy:** Face embeddings are stored by **UUID** (`<employee_id>.npy`) instead of employee names, validated with path containment checks, and deleted when an employee is deleted. Never commit `embeddings/` or `.env`.
- **Multi-worker note:** The login rate limiter is in-memory; put a reverse proxy (Nginx/Caddy with TLS) or Redis-backed limiter in front of Uvicorn for production deployments.
