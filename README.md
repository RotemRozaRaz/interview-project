# Notes API — Authentication & Foundations

A **FastAPI** backend with secure authentication and the foundations for a notes management system. Built with **SQLAlchemy**, **PostgreSQL**, and **Docker**.

---

## Tech Stack

| Layer        | Technology                      |
|-------------|----------------------------------|
| API         | FastAPI                          |
| ORM         | SQLAlchemy 2.x                   |
| Database    | PostgreSQL 16                    |
| Migrations  | Alembic                          |
| Auth        | JWT (PyJWT), bcrypt (passlib)    |
| Validation  | Pydantic, email-validator        |
| Runtime     | Docker, docker-compose           |

---

## Quick Start

### Using Docker

```bash
# Start PostgreSQL and API
docker-compose up -d

# Run database migrations (from project root)
docker-compose exec api bash -c "cd /app/backend && alembic upgrade head"

# API is available at http://localhost:8000
```

### Local Development (without Docker)

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate   # or `.venv\Scripts\activate` on Windows

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export DATABASE_URL="postgresql+psycopg://notes:notes@localhost:5432/notes"
export JWT_SECRET="your-secret-key"

# Ensure PostgreSQL is running, then run migrations
cd backend && alembic upgrade head && cd ..

# Start the API
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## Project Structure

```
interview-project/
├── backend/
│   ├── alembic/              # Database migrations
│   │   └── versions/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py       # Shared dependencies (DB session, auth)
│   │   │   └── routes/
│   │   │       ├── auth.py   # Register, login
│   │   │       └── users.py  # /me
│   │   ├── core/
│   │   │   ├── config.py     # Settings from env
│   │   │   └── security.py   # Password hashing, JWT
│   │   ├── db/               # SQLAlchemy base, session
│   │   ├── models/           # User, Note
│   │   ├── schemas/          # Pydantic request/response
│   │   └── main.py           # FastAPI app
│   ├── alembic.ini
│   └── db.py                 # Legacy DB helper
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

---

## API Endpoints

### Public

| Method | Path             | Description                    |
|--------|------------------|--------------------------------|
| GET    | `/`              | Status check                   |
| GET    | `/health`        | Health check                   |
| GET    | `/ping`          | Ping (returns `{"ping":"pong"}`) |
| POST   | `/auth/register` | Register new user, returns JWT |
| POST   | `/auth/login`    | Login, returns JWT             |

### Protected (requires `Authorization: Bearer <token>`)

| Method | Path   | Description                  |
|--------|--------|------------------------------|
| GET    | `/me`  | Current user profile         |

---

## Authentication

### Register

```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"password123","display_name":"Alice"}'
```

Response: `{"access_token":"eyJ...","token_type":"bearer"}`

### Login

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"password123"}'
```

### Access protected route

```bash
curl -X GET http://localhost:8000/me \
  -H "Authorization: Bearer <your-token>"
```

---

## Environment Variables

| Variable      | Required | Default                           | Description                    |
|---------------|----------|-----------------------------------|--------------------------------|
| `DATABASE_URL`| Yes      | —                                 | PostgreSQL connection string   |
| `JWT_SECRET`  | Yes      | —                                 | Secret for signing JWT tokens  |
| `JWT_ALG`     | No       | `HS256`                           | JWT algorithm                  |
| `JWT_EXPIRES_MIN` | No   | `60`                              | Token expiry in minutes        |

**Docker Compose** sets `DATABASE_URL` and `JWT_SECRET` for the `api` service. For production, override `JWT_SECRET` and use a secure value.

---

## Database Schema

### `users`

| Column         | Type        | Description             |
|----------------|-------------|-------------------------|
| id             | SERIAL      | Primary key             |
| email          | VARCHAR(320)| Unique, indexed         |
| password_hash  | VARCHAR(255)| bcrypt hash             |
| display_name   | VARCHAR(120)|                         |
| created_at     | TIMESTAMPTZ |                         |
| updated_at     | TIMESTAMPTZ |                         |

### `notes`

| Column    | Type        | Description              |
|-----------|-------------|--------------------------|
| id        | SERIAL      | Primary key              |
| owner_id  | INT         | FK → users.id (CASCADE)  |
| title     | VARCHAR(200)|                          |
| content   | TEXT        |                          |
| pinned    | BOOLEAN     | Default: false           |
| created_at| TIMESTAMPTZ |                          |
| updated_at| TIMESTAMPTZ |                          |

The `notes` table and ORM model exist, but **Notes CRUD endpoints are not yet implemented**.

---

## Security

- Passwords hashed with **bcrypt** via passlib
- JWT payload: `sub` (user id), `iat`, `exp`
- Secrets loaded from environment variables
- No refresh tokens (scope kept minimal)

---

## What’s Not Implemented

| Feature                  | Status                                              |
|--------------------------|-----------------------------------------------------|
| Notes CRUD API           | Schema ready; endpoints planned                     |
| Owner-only access rules  | Not implemented                                     |
| Automated tests          | Manual verification only                            |
| Note sharing             | Future scope                                        |

---

## Design Rationale

Priorities for this project:

1. **Security** — Correct auth, no plaintext passwords
2. **Architecture** — Clear separation (routes, deps, models, schemas)
3. **Extensibility** — Ready for notes CRUD, sharing, and tests

The authentication layer is complete and designed so future features can be added without refactoring.
