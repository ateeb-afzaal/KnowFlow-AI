# KnowFlow AI

**KnowFlow AI** is an AI-Powered Knowledge Management Platform backend built with **FastAPI**, **PostgreSQL**, **SQLAlchemy**, and **Alembic**.

This repository currently provides the verified, containerized backend foundation—user authentication, JWT-protected APIs, workspace CRUD with strict ownership isolation, database migrations, automated `pytest` suites, Ruff linting, Docker Compose orchestration, and GitHub Actions CI—ready for the upcoming Groq and LangChain AI integration phase.

---

## Implemented Features

- **User Registration & Authentication**
  - Argon2 password hashing via `pwdlib[argon2]`
  - Duplicate username and email conflict handling (`409 Conflict`)
  - JWT access token issuance and validation (`HS256`, required `exp` claim, `sub` user lookup)
  - Protected `/users/me` profile endpoint
- **Welcome Email Checkpoint**
  - FastAPI `BackgroundTasks` hook on registration that writes sanitized checkpoint entries to `email_checkpoint.log`
- **Workspace Management & Authorization**
  - Full CRUD (`POST`, `GET` list, `GET` by ID, `PATCH`, `DELETE`) under `/workspaces`
  - All workspace routes require a valid Bearer JWT token
  - Ownership-scoped queries (`owner_id == current_user.id`) prevent cross-user data access
- **Database & Migrations**
  - PostgreSQL 18 + SQLAlchemy 2.x ORM models (`users`, `workspaces`)
  - Alembic schema migrations (latest revision: `4109fc323054`)
- **Containerization & CI/CD**
  - `Dockerfile` (Python 3.13 slim) with automatic `alembic upgrade head` on container startup
  - `compose.yaml` running `db` (`postgres:18` with healthcheck and named `postgres_data` volume) and `web` (FastAPI)
  - GitHub Actions workflow (`.github/workflows/ci.yml`) running Ruff lint checks, Alembic migrations, and `pytest` against an isolated PostgreSQL 18 service

---

## Technology Stack

| Layer | Technology |
| --- | --- |
| Web Framework | FastAPI, Uvicorn |
| Language | Python 3.13 |
| Database | PostgreSQL 18 |
| ORM & Migrations | SQLAlchemy 2.1, Alembic, psycopg 3 |
| Validation & Settings | Pydantic v2, pydantic-settings |
| Security | python-jose (HS256 JWT), pwdlib (Argon2) |
| Testing & Linting | pytest, FastAPI TestClient (httpx), Ruff |
| Containers & CI | Docker, Docker Compose, GitHub Actions |

---

## Project Structure

```text
KnowFlow-AI/
├── .github/
│   └── workflows/
│       └── ci.yml                 # GitHub Actions CI pipeline
├── alembic/
│   ├── versions/                  # Database migration scripts (head: 4109fc323054)
│   └── env.py                     # Alembic environment configuration
├── app/
│   ├── core/
│   │   ├── config.py              # Environment-backed Pydantic settings
│   │   ├── dependencies.py        # JWT Bearer authentication dependency
│   │   ├── email.py               # BackgroundTasks welcome-email checkpoint logger
│   │   └── security.py            # Argon2 hashing & JWT creation
│   ├── db/
│   │   └── database.py            # SQLAlchemy engine, SessionLocal, Base, get_db
│   ├── modules/
│   │   ├── users/                 # User model, schemas, CRUD, and /users router
│   │   └── workspaces/            # Workspace model, schemas, CRUD, and /workspaces router
│   └── main.py                    # FastAPI app entrypoint and router registration
├── tests/
│   ├── conftest.py                # Isolated test DB engine, transactional rollback, fixtures
│   ├── test_users.py              # Registration, login, JWT validation, email log tests
│   ├── test_workspaces.py         # Workspace CRUD, validation, and ownership tests
│   └── ...                        # Database, client, rollback, and basic sanity tests
├── .dockerignore                  # Excludes secrets, venv, git, caches from Docker builds
├── .env.example                   # Placeholder environment variable template
├── .gitignore                     # Excludes .env*, .venv, logs, and caches from Git
├── alembic.ini                    # Alembic configuration
├── compose.yaml                   # Docker Compose services (db + web)
├── Dockerfile                     # Container image definition with migration startup
├── migrate_test_db.py             # Helper to apply Alembic migrations to knowflow_test_db
├── pyproject.toml                 # Ruff linter configuration
└── requirements.txt               # Pinned Python dependencies
```

---

## Local Installation & Setup

### 1. Clone and create a virtual environment

```bash
git clone https://github.com/ateeb-afzaal/KnowFlow-AI.git
cd KnowFlow-AI
python -m venv .venv
```

Activate the virtual environment:

- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **Linux / macOS:**
  ```bash
  source .venv/bin/activate
  ```

Install dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Environment Variable Configuration

Create `.env` for local development (never commit `.env`, `.env.test`, or `.env.docker`):

```env
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/knowflow_db
JWT_SECRET_KEY=replace-with-a-long-random-secret
```

Create `.env.test` for running `pytest` against an isolated test database:

```env
TEST_DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/knowflow_test_db
```

See [`.env.example`](.env.example) for the placeholder template.

### 3. PostgreSQL and Alembic Setup

Ensure PostgreSQL is running locally and both `knowflow_db` and `knowflow_test_db` databases exist, then apply migrations:

```bash
# Migrate local development database
alembic upgrade head

# Migrate isolated test database
python migrate_test_db.py
```

### 4. Run the Development Server

```bash
uvicorn app.main:app --reload
```

Interactive API documentation is available at `http://127.0.0.1:8000/docs`.

---

## Docker and Docker Compose Usage

### 1. Create `.env.docker` (local only, gitignored & dockerignored)

```env
POSTGRES_USER=postgres
POSTGRES_PASSWORD=YOUR_DOCKER_DB_PASSWORD
POSTGRES_DB=knowflow_db
DATABASE_URL=postgresql+psycopg://postgres:YOUR_DOCKER_DB_PASSWORD@db:5432/knowflow_db
JWT_SECRET_KEY=replace-with-a-long-random-secret
```

Note that `DATABASE_URL` uses the Compose service hostname `db` instead of `localhost`.

### 2. Build and Start Services

```bash
docker compose up --build -d
```

### 3. Automatic Startup Migrations & Persistence

- `db` runs `postgres:18` with a `pg_isready` health check and persists data in the named Docker volume `postgres_data`.
- `web` waits until `db` reports `healthy`, automatically runs `alembic upgrade head`, and then starts `uvicorn` via `exec` (`CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]`).
- Because `alembic upgrade head` is idempotent, container restarts apply only pending migrations and preserve existing database data.

### 4. Inspect Logs and Verify

```bash
docker compose ps
docker compose logs -f
curl http://localhost:8000/
```

---

## API Endpoints

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `/` | Public | Service health / running status |
| `POST` | `/users/register` | Public | Register user and enqueue welcome-email checkpoint |
| `POST` | `/users/login` | Public | Authenticate user and return Bearer JWT token |
| `GET` | `/users/me` | Bearer JWT | Get authenticated user profile |
| `POST` | `/workspaces` | Bearer JWT | Create a workspace owned by the current user |
| `GET` | `/workspaces` | Bearer JWT | List workspaces owned by the current user |
| `GET` | `/workspaces/{workspace_id}` | Bearer JWT | Retrieve a single owned workspace (`404` otherwise) |
| `PATCH` | `/workspaces/{workspace_id}` | Bearer JWT | Partially update an owned workspace |
| `DELETE` | `/workspaces/{workspace_id}` | Bearer JWT | Delete an owned workspace (`204 No Content`) |

---

## Testing and Linting

`tests/conftest.py` enforces that `TEST_DATABASE_URL` points to `knowflow_test_db` and wraps each test in a database transaction with savepoint rollback so test data does not persist across tests or affect `knowflow_db`.

```bash
# Run Ruff lint checks
ruff check .

# Run the full test suite
python -m pytest -v
```

---

## GitHub Actions CI

The workflow in [`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs automatically on pushes to `main` and pull requests targeting `main`:

1. Provisions an `ubuntu-latest` runner with a `postgres:18` service container (`knowflow_test_db`) and TCP health checks (`pg_isready -h 127.0.0.1`).
2. Sets CI-only `DATABASE_URL`, `TEST_DATABASE_URL`, and `JWT_SECRET_KEY` environment variables (no local `.env` files required).
3. Sets up Python `3.13` and installs dependencies from `requirements.txt`.
4. Runs `ruff check .` (fails the build on lint errors).
5. Runs `alembic upgrade head` against the CI test database.
6. Runs `python -m pytest -v` (fails the build on any test failure).

---

## Current Limitations

- **No AI / LLM capabilities implemented yet:** Groq, LangChain, LCEL, RAG, document ingestion, embeddings, and AI agents are **not** implemented in this version.
- **Email delivery is a local checkpoint log:** `send_welcome_email` appends a sanitized line to `email_checkpoint.log` rather than sending real SMTP/transactional emails.
- **No refresh tokens or RBAC roles yet:** Authentication uses short-lived (30-minute) stateless JWT access tokens.
- **No dedicated `/health` DB probe endpoint yet:** `GET /` returns application status only.

---

## Planned AI Architecture (Next Phases)

> **Status:** Planned design only—none of the components below are implemented yet.

To keep AI features modular and consistent with `app/modules/`, future AI work is structured in three incremental phases:

### Phase 1 — Groq LLM Integration

- **Dependencies:** `groq` (and `httpx` already present)
- **Configuration (`app/core/config.py`):** Add optional/typed `GROQ_API_KEY` and `GROQ_DEFAULT_MODEL` settings backed by environment variables (with safe test/CI overrides so existing non-AI tests do not require a real API key).
- **Service Layer (`app/modules/ai/service.py` or `app/services/llm_service.py`):** Encapsulate the Groq client with explicit timeouts, bounded retries for transient `429`/`5xx` errors, structured error mapping to HTTP `502`/`504`, and logging of prompt/completion token counts and request latency.
- **First Protected Endpoint (`POST /ai/generate` or `POST /workspaces/{workspace_id}/ai/suggest`):** Require `current_user: User = Depends(get_current_user)` (and workspace ownership check when workspace-scoped).

### Phase 2 — Structured AI Workspace Suggestions

- **Schemas (`app/modules/ai/schemas.py`):** Define strict Pydantic v2 request/response models (e.g., workspace topic, goal, suggested structure/tags/action items) with length/input validation.
- **Prompt Templates (`app/modules/ai/prompts.py`):** Centralize versioned prompt templates instructing JSON-only output matching the response schema.
- **Validation:** Parse and validate model output through Pydantic (`model_validate_json`) before returning responses to clients.

### Phase 3 — LangChain and LCEL

- **Dependencies:** `langchain-core`, `langchain-groq`
- **Chains & LCEL (`app/modules/ai/chains.py`):** Compose reusable `ChatPromptTemplate | ChatGroq | PydanticOutputParser` / `.with_structured_output(...)` pipelines using LangChain Expression Language (LCEL), keeping FastAPI routers thin and delegating orchestration to the AI module service layer.

