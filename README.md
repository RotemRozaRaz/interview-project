# Notes API

A REST API for managing notes with sharing, tagging, search, role-based authorization, and structured logging. Built with **FastAPI**, **SQLAlchemy 2.x**, **PostgreSQL**, and **Docker**.

---

## Tech Stack

| Layer         | Technology                           |
|---------------|--------------------------------------|
| API           | FastAPI                              |
| ORM           | SQLAlchemy 2.x (mapped_column style) |
| Database      | PostgreSQL 16                        |
| Migrations    | Alembic                              |
| Auth          | JWT (PyJWT), bcrypt (passlib)        |
| Validation    | Pydantic V2, email-validator         |
| Logging       | stdlib logging + python-json-logger  |
| Testing       | pytest, httpx                        |
| Runtime       | Docker, docker-compose               |

---

## Quick Start

### Using Docker

```bash
# Start PostgreSQL and API
docker-compose up -d

# Run database migrations
docker-compose exec api bash -c "cd /app/backend && alembic upgrade head"

# API is available at http://localhost:8000
```

### Local Development (without Docker)

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate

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

## Running Tests

Tests use an **in-memory SQLite** database — no Docker or PostgreSQL required.

```bash
# Install dependencies
pip install -r requirements.txt

# Run all 68 tests
pytest

# Run with verbose output
pytest -v

# Run a specific test file
pytest tests/test_notes.py -v
```

Test configuration lives in `pytest.ini` and `tests/conftest.py`. Each test gets a fresh database (tables created before, dropped after), so tests are fully isolated and can run in any order.

---

## Project Structure

```
interview-project/
├── backend/
│   ├── alembic/                  # Database migrations
│   │   └── versions/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py           # DB session + auth dependencies
│   │   │   └── routes/
│   │   │       ├── auth.py       # POST /auth/register, /auth/login
│   │   │       ├── users.py      # GET /me
│   │   │       ├── notes.py      # CRUD + search/filter on /notes
│   │   │       ├── shares.py     # /notes/{id}/shares management
│   │   │       ├── tags.py       # /tags namespace (per-user)
│   │   │       └── note_tags.py  # /notes/{id}/tags assignment
│   │   ├── core/
│   │   │   ├── config.py         # Settings from environment
│   │   │   ├── security.py       # Password hashing, JWT
│   │   │   └── logging.py        # Structured JSON logging setup
│   │   ├── db/                   # SQLAlchemy engine, session, base
│   │   ├── middleware/
│   │   │   ├── authorization.py  # Role-based note access control
│   │   │   └── request_context.py# Request ID, timing, context vars
│   │   ├── models/               # User, Note, NoteShare, Tag, NoteTag
│   │   ├── schemas/              # Pydantic request/response models
│   │   └── main.py               # FastAPI app, middleware, routers
│   └── alembic.ini
├── tests/
│   ├── conftest.py               # Fixtures, in-memory SQLite setup
│   ├── test_auth.py              # 8 tests
│   ├── test_users.py             # 2 tests
│   ├── test_notes.py             # 11 tests
│   ├── test_search.py            # 10 tests
│   ├── test_shares.py            # 11 tests
│   ├── test_tags.py              # 6 tests
│   ├── test_note_tags.py         # 7 tests
│   └── test_authorization.py     # 13 tests
├── docker-compose.yml
├── Dockerfile
├── pytest.ini
└── requirements.txt
```

---

## API Endpoints

### Public

| Method | Path             | Description                        |
|--------|------------------|------------------------------------|
| GET    | `/`              | Status check                       |
| GET    | `/health`        | Health check                       |
| GET    | `/ping`          | Ping                               |
| POST   | `/auth/register` | Register new user, returns JWT     |
| POST   | `/auth/login`    | Login, returns JWT                 |

### Protected (requires `Authorization: Bearer <token>`)

| Method | Path                        | Description                              |
|--------|-----------------------------|------------------------------------------|
| GET    | `/me`                       | Current user profile                     |
| POST   | `/notes`                    | Create a note                            |
| GET    | `/notes`                    | List own notes (supports `?q=` and `?tag_ids=`) |
| GET    | `/notes/{id}`               | Get a note                               |
| PUT    | `/notes/{id}`               | Update a note                            |
| DELETE | `/notes/{id}`               | Delete a note                            |
| POST   | `/notes/{id}/shares`        | Share a note with another user           |
| GET    | `/notes/{id}/shares`        | List shares for a note                   |
| PATCH  | `/notes/{id}/shares/{sid}`  | Update share permission                  |
| DELETE | `/notes/{id}/shares/{sid}`  | Remove a share                           |
| GET    | `/notes/{id}/tags`          | Get tags on a note                       |
| PUT    | `/notes/{id}/tags`          | Set tags on a note (replace all)         |
| POST   | `/tags`                     | Create a tag                             |
| GET    | `/tags`                     | List own tags                            |

### Search and Filtering

`GET /notes` accepts optional query parameters:

- `q` — full-text search across title and content (case-insensitive, `ILIKE`)
- `tag_ids` — filter by tag IDs (AND logic: notes must have all specified tags)

```bash
# Search by keyword
curl "http://localhost:8000/notes?q=meeting" -H "Authorization: Bearer <token>"

# Filter by tags
curl "http://localhost:8000/notes?tag_ids=1&tag_ids=3" -H "Authorization: Bearer <token>"

# Combined
curl "http://localhost:8000/notes?q=meeting&tag_ids=1" -H "Authorization: Bearer <token>"
```

---

## Data Model

```
┌──────────┐       ┌──────────┐       ┌──────────────┐
│  users   │1────*│  notes   │1────*│ note_shares  │
│          │       │          │       │              │
│ id (PK)  │       │ id (PK)  │       │ id (PK)      │
│ email    │       │ owner_id │──FK   │ note_id      │──FK
│ password │       │ title    │       │ shared_with_id│──FK → users
│ display  │       │ content  │       │ permission   │ (read|edit)
│ created  │       │ pinned   │       │ created_at   │
│ updated  │       │ created  │       └──────────────┘
└──────────┘       │ updated  │
     │1            └──────────┘
     │                  │*
     │*                 │
┌──────────┐       ┌──────────┐
│   tags   │*────*│ note_tags│
│          │       │          │
│ id (PK)  │       │ id (PK)  │
│ owner_id │──FK   │ note_id  │──FK
│ name     │       │ tag_id   │──FK
│ created  │       └──────────┘
└──────────┘
```

### Key Constraints

| Constraint                  | Purpose                                    |
|-----------------------------|--------------------------------------------|
| `uq_tags_owner_name`       | Tag names unique per user                  |
| `uq_note_shares_note_user` | Cannot share same note with same user twice|
| `uq_note_tags_note_tag`    | Prevents duplicate tag assignments         |
| `ON DELETE CASCADE`         | All foreign keys cascade on delete         |

---

## Authorization Model

Authorization is enforced by **middleware** (`NoteAuthorizationMiddleware`), not by route-level dependencies. Every request matching `/notes/{id}` is intercepted and checked before reaching the route handler.

### Role Hierarchy

```
owner > edit > read
```

### Permission Matrix

| Action              | Owner | Edit Share | Read Share | No Relation |
|---------------------|-------|------------|------------|-------------|
| GET note            | Yes   | Yes        | Yes        | 404         |
| PUT note            | Yes   | Yes        | 403        | 404         |
| DELETE note         | Yes   | 403        | 403        | 404         |
| Manage shares       | Yes   | 403        | 403        | 404         |
| GET note tags       | Yes   | Yes        | Yes        | 404         |
| PUT note tags       | Yes   | Yes        | 403        | 404         |

Users with **no relation** to a note receive `404 Not Found` (not `403 Forbidden`) to avoid leaking the existence of notes they cannot access.

---

## Edge Cases

| Scenario                           | Behavior                          |
|------------------------------------|-----------------------------------|
| Register with existing email       | `409 Conflict`                    |
| Share with non-existent user       | `404 Not Found`                   |
| Share note you don't own           | `403 Forbidden`                   |
| Share note with yourself           | `400 Bad Request`                 |
| Access note without permission     | `404 Not Found` (hides existence) |
| Duplicate tags on same note        | Deduplicated silently             |
| Empty tag name                     | Pydantic `422` validation error   |
| Duplicate tag name (same user)     | `409 Conflict`                    |

---

## Structured Logging

Every operation produces structured JSON logs to stdout, ready for ingestion by ELK, Datadog, CloudWatch, or any log aggregator.

### Sample Log Output

```json
{
  "timestamp": "2026-02-14T10:30:45+0000",
  "level": "INFO",
  "logger": "backend.app.api.routes.notes",
  "message": "note created",
  "request_id": "a1b2c3d4e5f6",
  "user_id": 1,
  "note_id": 42
}
```

### What Gets Logged

| Module         | Events                                                        | Level   |
|----------------|---------------------------------------------------------------|---------|
| auth.py        | User registered, login success, email conflict, bad password  | INFO/WARN |
| deps.py        | Invalid token, user not found                                 | WARN    |
| notes.py       | Note created/retrieved/updated/deleted, notes listed          | INFO    |
| shares.py      | Share created/updated/deleted, self-share/duplicate/not-found | INFO/WARN |
| tags.py        | Tag created, duplicate name, tags listed                      | INFO/WARN |
| note_tags.py   | Tags retrieved/updated, invalid tag IDs                       | INFO/WARN |
| authorization  | Access granted, no access, insufficient permission            | INFO/WARN |
| request_context| Request completed (method, path, status, duration_ms)         | INFO    |

### Request Correlation

Every request gets a unique `request_id` (12-char hex) propagated via `contextvars`. All log lines from the same request share the same `request_id`, and authenticated requests also include `user_id`. The `X-Request-ID` response header returns the ID to the client for support/debugging.

---

## Environment Variables

| Variable          | Required | Default  | Description                  |
|-------------------|----------|----------|------------------------------|
| `DATABASE_URL`    | Yes      | --       | PostgreSQL connection string |
| `JWT_SECRET`      | Yes      | --       | Secret for signing JWTs      |
| `JWT_ALG`         | No       | `HS256`  | JWT algorithm                |
| `JWT_EXPIRES_MIN` | No       | `60`     | Token expiry in minutes      |
| `LOG_LEVEL`       | No       | `INFO`   | Logging level (DEBUG/INFO/WARNING/ERROR) |

---

## Design Decisions

### Why middleware for authorization instead of route dependencies

FastAPI's `Depends()` system is great for extracting data (DB sessions, current user), but authorization logic that applies uniformly to all `/notes/{id}` routes belongs in middleware. This gives us:

- **Single enforcement point** — impossible to forget authorization on a new endpoint. Any route under `/notes/{id}` is automatically protected.
- **Consistent 404/403 responses** — the middleware handles not-found and permission errors before the route handler ever runs.
- **Separation of concerns** — route handlers focus on business logic, not permission checks.

### Why `404` instead of `403` for unauthorized access

If a user has no relation to a note (not the owner, no share), we return `404 Not Found` instead of `403 Forbidden`. A `403` would confirm the note exists, which leaks information. This is a standard security practice (GitHub does the same for private repositories).

### Why `ILIKE` for search instead of full-text search

`ILIKE` with `%pattern%` is simple, requires no extra PostgreSQL extensions or index configuration, and is sufficient for the current scale. If performance becomes an issue with large datasets, this can be upgraded to PostgreSQL's built-in `tsvector`/`tsquery` full-text search without changing the API contract.

### Why AND logic for tag filtering

When filtering by multiple tags (`?tag_ids=1&tag_ids=3`), notes must have **all** specified tags (AND logic). This is more useful for narrowing results than OR logic — users typically want "notes tagged with both `work` AND `urgent`", not "notes tagged with either".

### Why per-user tag namespaces

Tags are scoped to the user who created them (`UniqueConstraint("owner_id", "name")`). Each user has their own tag vocabulary. When tags are assigned to a note, they must belong to the **note's owner**, keeping tag ownership consistent.

### Why SQLite for tests instead of PostgreSQL

Tests use an in-memory SQLite database with `StaticPool` for speed and zero infrastructure requirements. No Docker, no running database — just `pytest`. This means:

- Tests run in ~15 seconds (all 68)
- CI/CD pipelines need no database service
- `PRAGMA foreign_keys=ON` enables cascade behavior matching PostgreSQL

The middleware's `SessionLocal` is patched in `conftest.py` so the authorization middleware also uses the test database.

### Why structured JSON logging

Plain text logs are human-readable but machine-hostile. Structured JSON logs give us:

| Concern              | Without logging           | With structured logging                    |
|----------------------|---------------------------|--------------------------------------------|
| Debugging            | Reproduce manually        | Search by `request_id`, `user_id`, `note_id` |
| Security auditing    | No record of events       | Full audit trail with timestamps           |
| Incident response    | Unknown impact            | Filter by time range + user_id             |
| Performance          | No visibility             | `duration_ms` on every request             |
| Request correlation  | Cannot connect events     | `request_id` ties all logs from one request |
| Production monitoring| Blind                     | JSON feeds directly into ELK/Datadog/CloudWatch |

We use stdlib `logging` + `python-json-logger` (one lightweight dependency) rather than a framework like `structlog` — it plugs into Python's existing logging ecosystem with no new abstractions.

### Why `contextvars` for request context

`request_id` and `user_id` are propagated via `contextvars.ContextVar`, not by passing the request object through the call stack. This means any code anywhere in the request lifecycle can emit a log line with the correct `request_id` and `user_id` without needing access to the `Request` object.

### Why Pydantic V2 `model_config` instead of `class Config`

Pydantic V2 deprecated the inner `class Config` pattern. All schemas use `model_config = ConfigDict(from_attributes=True)` to avoid deprecation warnings and stay compatible with future Pydantic releases.

### Why `filterwarnings = error` in pytest

`pytest.ini` sets `filterwarnings = error` as the base, promoting all warnings to errors. This catches regressions early — if a dependency introduces a new deprecation warning, CI fails instead of silently accumulating warnings. The only exception is `passlib`'s internal `crypt` deprecation, which is suppressed with an explicit ignore rule since it's a third-party issue.
