# KnowFlow AI

**KnowFlow AI** is a workspace-based knowledge management backend that lets authenticated users upload documents, perform semantic search, and ask questions grounded in their documents using retrieval-augmented generation (RAG).

Built with **FastAPI**, **PostgreSQL + pgvector**, **SQLAlchemy**, **Alembic**, **sentence-transformers**, **LangChain**, and **Groq**.

> **Project status:** Backend MVP implemented and verified locally. The latest reported local suite passed **73 tests**. This is a development/internship project, not a production security or reliability certification.

## Implemented Features

- **Authentication:** Registration and login, Argon2 password hashing, JWT-protected endpoints, and authenticated user profile.
- **Workspace management:** Create, list, view, update, and delete workspaces; ownership checks prevent users from accessing other users' workspaces.
- **Document ingestion:** Authenticated, workspace-scoped PDF/TXT upload; size/type validation; text extraction and chunking; persistent file storage; database metadata and associated chunks.
- **Vector indexing:** Local `sentence-transformers/all-MiniLM-L6-v2` embeddings (384 dimensions) saved to PostgreSQL using pgvector.
- **Semantic search:** Workspace-scoped cosine-distance retrieval with optional relevance filtering.
- **Document Q&A (RAG):** Retrieve relevant chunks and ask Groq through a LangChain pipeline; return generated answers with numbered source references. RAG uses a cosine-distance cutoff currently set to `0.5` (an experimental, not universally calibrated threshold).
- **Error handling:** Return an empty-source response when no chunks match; map recognized Groq service failures to HTTP `503`.
- **Automated checks:** pytest, Ruff, Alembic migrations, and Docker Compose support.
- **Welcome-email checkpoint:** Registration logs a checkpoint locally; this is not real email delivery.

## Technology Stack

| Area | Tools |
| --- | --- |
| Backend | Python 3.13, FastAPI, Uvicorn |
| Database | PostgreSQL 18, pgvector, SQLAlchemy, psycopg, Alembic |
| Embeddings | sentence-transformers, `all-MiniLM-L6-v2` |
| RAG | LangChain LCEL, Groq |
| Authentication | JWT (`python-jose`), Argon2 (`pwdlib`) |
| Validation | Pydantic v2, pydantic-settings |
| Testing | pytest, FastAPI TestClient, Ruff |
| Deployment | Docker, Docker Compose |

## Project Layout

```text
app/
  core/                 # Settings, auth dependencies, security, email checkpoint
  db/                   # Database connection and session management
  modules/
    users/              # Registration, login and profile
    workspaces/         # Workspace CRUD and owner authorization
    documents/          # Upload, extraction, embeddings, chunk persistence,
                        # pgvector retrieval, RAG, API schemas/routes
    ai/                 # Groq and LangChain features (where implemented)
alembic/versions/       # Database schema migrations
tests/                  # API, database, upload, retrieval and RAG tests
compose.yaml            # PostgreSQL + FastAPI services
Dockerfile
requirements.txt
.env.example             # Placeholder configuration only
```

## Getting Started

### Requirements

- Python 3.13
- Docker and Docker Compose (recommended for PostgreSQL + pgvector)
- A Groq API key for live question answering

### 1. Clone and install

```powershell
git clone https://github.com/ateeb-afzaal/KnowFlow-AI.git
cd KnowFlow-AI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On Linux or macOS, activate the environment with `source .venv/bin/activate`.

### 2. Configure environment variables

Create local environment files as appropriate for your setup. **Never commit real keys or passwords.** Use `.env.example` as a starting point, then check `app/core/config.py`, `compose.yaml`, and the database setup for the currently supported variable names.

Example local settings (replace all placeholders and use your actual configured database port):

```dotenv
DATABASE_URL=postgresql+psycopg://knowflow:YOUR_PASSWORD@127.0.0.1:5433/knowflow_db
JWT_SECRET_KEY=REPLACE_WITH_LONG_RANDOM_SECRET
GROQ_API_KEY=REPLACE_WITH_GROQ_API_KEY
```

For test execution, configure an **isolated** `knowflow_test_db` using the test database configuration expected by `tests/conftest.py` and `migrate_test_db.py`. Do not point tests to your main development database.

The Docker environment uses the Compose database hostname `db` (rather than `localhost`) in `DATABASE_URL`; see `compose.yaml` and your local `.env.docker` file for matching credentials.

### 3. Run with Docker

```powershell
docker compose up -d --build
docker compose ps
```

The database service uses the pgvector-enabled PostgreSQL image. Database migrations are applied as part of the web-container startup configuration.

Open **http://127.0.0.1:8000/docs** for Swagger UI.

### 4. Run locally (alternative)

With PostgreSQL/pgvector running, database configuration in place, and migrations applied:

```powershell
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

To migrate the separate test database, use `python migrate_test_db.py` after configuring its connection.

## Main API Endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/users/register` | Register a user |
| `POST` | `/users/login` | Obtain JWT |
| `GET` | `/users/me` | Current user profile |
| `POST`, `GET` | `/workspaces` | Create or list owned workspaces |
| `GET`, `PATCH`, `DELETE` | `/workspaces/{workspace_id}` | Manage an owned workspace |
| `POST` | `/workspaces/{workspace_id}/documents` | Upload a PDF or TXT document |
| `POST` | `/workspaces/{workspace_id}/search` | Semantic search within a workspace |
| `POST` | `/workspaces/{workspace_id}/ask` | Ask questions grounded in workspace documents |

The document and workspace APIs require a valid Bearer JWT. Ownership checks occur before workspace-specific document access.

### RAG question example

**Request:** `POST /workspaces/1/ask`

```json
{
  "question": "Which technologies does KnowFlow AI use?"
}
```

**Illustrative response** (IDs and wording will vary):

```json
{
  "answer": "The document describes FastAPI, PostgreSQL, pgvector, LangChain, and Groq. [1]",
  "sources": [
    {
      "document_id": 1,
      "filename": "knowflow_test.txt",
      "chunk_id": 1
    }
  ]
}
```

When no chunks satisfy the current relevance cutoff, `/ask` returns a no-content answer and `"sources": []` without querying Groq.

## Tests and Linting

```powershell
python -m ruff check .
python -m pytest -q
```

The last locally reported run completed with **73 passing tests**. Tests cover authentication, workspace ownership, document ingestion, vector retrieval, RAG service behavior, citations, and Groq error mapping.

> **CI note:** The existing GitHub Actions workflow should be reviewed before claiming CI is green. Database-backed tests and Alembic migrations that use `VECTOR(384)` require pgvector to be available on the CI PostgreSQL service, not just plain `postgres:18`.

## Current Limitations

- Citation filtering matches citation numbers in the generated text to retrieved chunks; it does **not** independently prove a claim is supported by a citation.
- The `0.5` cosine-distance cutoff has been exercised against a few cases, but needs a larger relevance evaluation set before production use.
- A document uploaded twice may create duplicate records; automatic deduplication is not yet implemented.
- The known Groq API failure cases are handled, but broader operational monitoring, rate limiting, and production hardening remain future work.
- The registration welcome email is a local checkpoint, not actual email delivery.
- LangGraph/agent orchestration is **not yet implemented**.

## Development and Secret Safety

Keep `.env`, `.env.test`, `.env.docker`, local uploads, and database backups out of Git. Use placeholder secrets in `.env.example`. Rotate any credentials or JWT signing secrets that were previously shared in logs or screenshots.

## Planned Improvements

- Broader evaluation of retrieval quality and citation reliability
- Improved error handling and operational observability
- Duplicate document detection
- CI validation using PostgreSQL with pgvector enabled
- Future LangGraph agent workflows (separate phase)
