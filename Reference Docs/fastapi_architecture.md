# Modern Backend Architecture: FastAPI

This document outlines the architecture, structure, and design principles for migrating the legacy PHP backend to a modern, scalable Python **FastAPI** application.

---

## 1. Top-Level Folder Structure

We will adopt a **domain-driven** package structure, combined with clear layer separation (Router → Service → Repository). This ensures that business logic is completely decoupled from HTTP transport.

```text
backend/
├── app/
│   ├── core/                   # App-wide settings, config, security setup
│   │   ├── config.py           # Pydantic BaseSettings (DB URL, JWT Secret)
│   │   ├── security.py         # Password hashing, JWT token generation
│   │   └── dependencies.py     # FastAPI Depends: get_db, get_current_user
│   │
│   ├── database/               # Database connection & ORM base
│   │   └── session.py          # SQLAlchemy engine and sessionmaker
│   │
│   ├── models/                 # SQLAlchemy 2.0 ORM Models (Table Definitions)
│   │   ├── user.py
│   │   ├── billing.py
│   │   ├── announcement.py
│   │   └── registry.py
│   │
│   ├── schemas/                # Pydantic v2 Models (Data Validation / Serialization)
│   │   ├── user_schema.py      # UserCreate, UserResponse, Token
│   │   ├── billing_schema.py
│   │   └── ...
│   │
│   ├── services/               # Business Logic Layer
│   │   ├── auth_service.py     # Login, registration logic
│   │   ├── billing_service.py  # Utility calculations (Rent + Electricity + Water)
│   │   └── ...
│   │
│   ├── api/                    # HTTP Transport Layer (Routers)
│   │   ├── v1/                 # API Versioning
│   │   │   ├── auth.py
│   │   │   ├── users.py
│   │   │   ├── billing.py
│   │   │   ├── announcements.py
│   │   │   └── registry.py
│   │   └── router.py           # Aggregates v1 sub-routers
│   │
│   └── main.py                 # FastAPI application instantiation & middleware
│
├── alembic/                    # Database migrations (schema version control)
├── tests/                      # Pytest suite
├── requirements.txt
└── .env
```

---

## 2. Core Modules

The monolith will be logically separated into five primary domain modules:

### 1. `Auth` Module
- **Responsibility**: Authenticates users and issues JWT (JSON Web Tokens).
- **Key Operations**:
  - `POST /api/v1/auth/token` -> Validates email/password, returns access token.
  - `POST /api/v1/auth/refresh` -> Issues new token.

### 2. `Users` Module
- **Responsibility**: Manages the consolidated `users` table (Admin, Member, Staff).
- **Key Operations**:
  - `GET /api/v1/users/me` -> Fetch current logged-in profile.
  - CRUD operations restricted to `ADMIN` role.

### 3. `Billing` Module (Complex Business Logic)
- **Responsibility**: Handles monthly maintenance bills, utility sub-line items, and payment status updates.
- **Key Operations**:
  - `POST /api/v1/billing/generate` -> Given member & current meter readings, the service layer queries previous readings, multiplies by active rates, generates line items (`bills`), and creates the [billing](file:///c:/Users/harsh/Documents/GitHub/Society-Management-App/legacy-reference/HMS-2/admin/Bill/admin_class.php#22-76) header.
  - `POST /api/v1/billing/{id}/pay` -> Accepts an `amount_paid`, calculates change, and flips status to `PAID`.

### 4. `Announcements` Module
- **Responsibility**: Manages society notice board.
- **Key Operations**:
  - `GET /api/v1/announcements` -> Publicly readable by `ADMIN` and `MEMBER`.
  - `POST /api/v1/announcements` -> Restricted to `ADMIN`.

### 5. `Registry` Module
- **Responsibility**: Tracks visitor entry and exit.
- **Key Operations**:
  - `POST /api/v1/registry/entry` -> Records a new visitor (restricted to `STAFF` and `ADMIN`).
  - `PATCH /api/v1/registry/{id}/checkout` -> Stamps the `exit_time`.

---

## 3. Strict Separation of Concerns

To avoid the "God object" anti-pattern prevalent in the legacy PHP code (where DB connection, SQL injection, HTML rendering, and business math all lived in one file), we will enforce a strict 3-tier architecture:

| Layer | Component | Responsibility | Rule |
|---|---|---|---|
| **Transport** | `api/v1/*.py` (Routers) | Accept HTTP Requests, extract path/query parameters, return JSON responses. | **No business logic or SQL queries.** Must immediately delegate to Services. |
| **Logic** | `services/*.py` | The "Brain". Math calculations (e.g. utility rates), enforcing rules (e.g. "Amount paid must be >= total"), business validations. | **No HTTP knowledge.** Returns raw Python objects/dicts or raises custom exceptions. |
| **Data Access** | `models/` & DB session | Interacts directly with PostgreSQL via SQLAlchemy. Defines relationships and keys. | **Dumb entities.** Should only represent table state. |
| **Validation** | `schemas/*.py` | Uses Pydantic to ensure incoming payload shapes are correct. Triggers automatic 422 Unprocessable Entity if invalid. | Ensures bad data never reaches the Service layer. |

---

## 4. API Design Principles

When implementing the endpoints, we will adhere to these modern RESTful principles:

1. **Plural Nouns**: Routes must be plural nouns representing resources.
   - ❌ `POST /api/v1/billing/create_bill`
   - ✅ `POST /api/v1/billings`
2. **Standardized HTTP Methods**:
   - `GET` for retrieval (Idempotent).
   - `POST` for creation (Not idempotent).
   - `PATCH` for partial updates (e.g., updating payment status).
   - `DELETE` for removal.
3. **Stateless Authentication**:
   - Dropping the PHP `$_SESSION`.
   - All requests require an `Authorization: Bearer <TOKEN>` header.
   - Validation is injected via FastAPI's `Depends(get_current_user)`.
4. **Role-Based Access Control (RBAC)**:
   - Specific routers or methods will be protected by secondary dependencies: `Depends(require_admin_role)`.
   - If a `MEMBER` tries to access `POST /api/v1/users`, it returns `403 Forbidden` automatically.
5. **Standardized Error Handling**:
   - Instead of returning `{status: 2}` like the old PHP AJAX, FastAPI will raise standardized HTTP exceptions:
   ```json
   {
       "detail": "Amount paid cannot be less than the total due."
   }
   ```
6. **Automatic Interactive Documentation**:
   - FastAPI automatically generates OpenAPI (Swagger) documentation available at `/docs` during local development, documenting all Pydantic schemas and endpoints for the React developers.
