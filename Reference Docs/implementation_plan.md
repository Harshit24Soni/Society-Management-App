# MVP Implementation Plan: Society Management System

This document is the consolidated, single source of truth for the Phase 1 MVP (Minimum Working System). It strips out all advanced features to focus strictly on translating the legacy PHP core business logic into a modern, robust React + FastAPI + PostgreSQL architecture.

---

## 1. Final Cleaned Architecture (MVP)

**Tech Stack**:
- **Database**: PostgreSQL (Synchronous driver: `psycopg2-binary`)
- **Backend**: FastAPI, SQLAlchemy 2.0 (Sync sessions), Pydantic v2
- **Frontend**: React (Vite), React Router v6, Axios, React Query, Zustand

**Consolidated Mapping**:
| Business Logic / Legacy Feature | Service Layer (`app/services/`) | API Endpoint (`app/api/v1/`) | React Component (`src/features/`) |
|---|---|---|---|
| Role-based Session Login | `auth_service.py` (bcrypt + JWT) | `POST /auth/login` | `pages/Auth/Login.jsx` |
| Member CRUD | `user_service.py` | `GET/POST /users` | `features/users/UserList.jsx` |
| Notices CRUD | `announcement_service.py` | `GET/POST /announcements` | `features/announcements/NoticeBoard.jsx` |
| Visitor Registry logs | `registry_service.py` | `POST /registry/entry` | `features/registry/VisitorLogs.jsx` |
| Bill Math (Rent + Water + Elec) | `billing_service.py` (Math logic) | `POST /billings/generate` | `features/billing/BillingList.jsx` |
| Bill Payment Status | `billing_service.py` | `PATCH /billings/{id}/pay` | `features/billing/BillingList.jsx` |

**Conflict Resolutions**:
- *Sync vs Async*: The system will use synchronous `psycopg2` for SQLAlchemy to simplify logic and eradicate async session edge cases for the MVP.
- *Schema vs Models*: Schemas strictly map to Models using UUIDs as primary keys, `TIMESTAMPTZ` for dates, and Enums for standard statuses.

---

## 2. Strict File Structure

### Backend (`backend/app/`)
```text
├── main.py
├── core/
│   ├── config.py, security.py, dependencies.py, exceptions.py
├── database/
│   └── session.py
├── models/
│   ├── base.py, user.py, billing.py, announcement.py, registry.py
├── schemas/
│   ├── user.py, billing.py, announcement.py, registry.py, token.py
├── services/
│   ├── auth_service.py, user_service.py, billing_service.py, announcement_service.py, registry_service.py
└── api/
    └── v1/
        ├── router.py
        ├── auth.py, users.py, billings.py, announcements.py, registry.py
```

### Frontend (`frontend/src/`)
```text
├── main.jsx, App.jsx
├── services/api.js
├── store/useAuthStore.js
├── routes/AppRouter.jsx, ProtectedRoute.jsx
├── components/ (Generic UI buttons, tables)
├── pages/
│   ├── Auth/Login.jsx
│   ├── Admin/Dashboard.jsx
│   └── Member/Dashboard.jsx
└── features/
    ├── users/UserList.jsx
    ├── billing/BillingList.jsx
    ├── announcements/NoticeBoard.jsx
    └── registry/VisitorLogs.jsx
```

---

## 3. Step-by-Step MVP Execution Plan

### Phase 1: Backend Foundation
1. **Project setup**: Create virtualenv, `pip install fastapi uvicorn sqlalchemy psycopg2-binary alembic passlib[bcrypt] python-jose pydantic-settings`. Setup `backend/app/core/config.py`.
2. **Database setup**: Create `backend/app/database/session.py`.
3. **SQLAlchemy models**: Translate schemas into `models/base.py`, `models/user.py`, `models/billing.py`, `models/announcement.py`, `models/registry.py`.
4. **Alembic migrations**: `alembic init alembic`. Run `alembic revision --autogenerate` and `alembic upgrade head`.

### Phase 2: Core Backend Features
5. **Authentication system**: Setup `core/security.py`, `core/dependencies.py`, `services/auth_service.py`, `api/v1/auth.py`. 
6. **User APIs**: Setup `schemas/user.py`, `services/user_service.py`, `api/v1/users.py`.
7. **Billing service + APIs**: Setup `schemas/billing.py`, `services/billing_service.py`, `api/v1/billings.py`.
8. **Announcement APIs**: Setup `schemas/announcement.py`, `services/announcement_service.py`, `api/v1/announcements.py`.
9. **Registry APIs**: Setup `schemas/registry.py`, `services/registry_service.py`, `api/v1/registry.py`.

### Phase 3: Frontend Foundation & Auth
10. **React setup**: `npm create vite@latest frontend`. Install `axios react-router-dom @tanstack/react-query zustand`.
11. **API & Store**: Setup `src/services/api.js` (Axios CORS) and `src/store/useAuthStore.js`.
12. **Routing & Auth pages**: Setup `routes/AppRouter.jsx`, `ProtectedRoute.jsx`, `pages/Auth/Login.jsx`.

### Phase 4: Frontend Dashboards & Integration
13. **Dashboard Framework**: Create `pages/Admin/Dashboard.jsx` and Layouts.
14. **Billing UI**: Create `features/billing/BillingList.jsx`.
15. **Ancillary UI**: Create `features/users/UserList.jsx`, `features/announcements/NoticeBoard.jsx`, `features/registry/VisitorLogs.jsx`.

---

## 4. Safe Execution Strategy

- **What can break**: Database constraint errors during initial seeding. Circular imports in FastAPI when wiring models to schemas. CORS issues between React and FastAPI.
- **How to test it**: Backend: Use FastAPI Swagger UI (`/docs`) to test endpoints interactively before touching React. Frontend: Inspect Network tab to verify JWT transmission.
- **How to debug quickly**: Backend: Rely on `Loguru` formatting in the terminal and SQLAlchemy `echo=True` to print raw SQL. Frontend: Rely on React Query Devtools.

---

## 5. First Implementation Step (Ready to Code)

**Step**: Phase 1.1 & 1.2 (Project Setup & Database Foundation)
**Action**: 
We will initialize the Python environment, install `requirements.txt`, and build `core/config.py` and `database/session.py`.
