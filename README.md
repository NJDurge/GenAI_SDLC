# Multi-Agent SDLC Platform

An AI-powered platform that automates the full Software Development Life Cycle
using six specialized AI agents orchestrated by **LangGraph**.

---

## What it does

Submit a requirement like:
> "Build a Todo API using FastAPI with CRUD operations."

The platform runs it through six agents in sequence and returns:

| Agent | Output |
|---|---|
| Requirement | User stories, acceptance criteria, ambiguities |
| Design | Architecture, API endpoints, database schema |
| Coding | Full source code files, project structure |
| Testing | pytest test files, edge cases |
| Review | Quality score (1–10), issues, security check |
| Documentation | README, API docs, setup guide |

---

## Tech Stack

- **FastAPI** — API framework
- **LangGraph** — Agent orchestration (state machine)
- **EPAM DIAL** — LLM provider (OpenAI-compatible)
- **PostgreSQL** — Persistent storage (via SQLAlchemy 2.0 Async)
- **Redis** — Response caching
- **Alembic** — Database migrations
- **structlog** — Structured JSON logging
- **LangSmith** — Agent tracing & observability
- **Docker Compose** — Local development environment

---

## Quick Start

### 1. Clone and configure

```bash
cp .env.example .env
# Edit .env and fill in DIAL_API_KEY, DIAL_API_BASE
```

### 2. Start with Docker Compose

```bash
docker-compose up
```

API is available at: http://localhost:8000  
Swagger UI: http://localhost:8000/docs  
PgAdmin: http://localhost:5050 (admin@admin.com / admin)

### 3. Run a workflow

```bash
curl -X POST http://localhost:8000/api/v1/workflows \
  -H "Content-Type: application/json" \
  -d '{"user_requirement": "Build a Todo API using FastAPI with CRUD operations."}'
```

---

## Local Development (without Docker)

```bash
# Create virtual environment
python -m venv .venv
.venv\Scripts\activate       # Windows
source .venv/bin/activate    # macOS/Linux

# Install dependencies
pip install -e ".[dev]"

# Start PostgreSQL + Redis (Docker still needed for these)
docker-compose up postgres redis -d

# Run database migrations
alembic upgrade head

# Start the API server
uvicorn app.main:app --reload
```

---

## Running Tests

```bash
pytest                          # All tests
pytest tests/unit/              # Unit tests only
pytest --cov=app --cov-report=html  # With coverage report
```

---

## Project Structure

```
app/
├── agents/          ← Six SDLC agents (each has one job)
├── graph/           ← LangGraph state machine connecting agents
├── services/        ← Business logic + LLM provider adapter
├── repositories/    ← Database access layer (no SQL in routes)
├── models/          ← SQLAlchemy ORM models
├── schemas/         ← Pydantic request/response schemas
├── api/             ← FastAPI routes
├── infrastructure/  ← DB, Redis, logging setup
├── core/            ← Constants, exceptions, middleware
└── config/          ← Settings (loaded from .env)
```

---

## Environment Variables

See [.env.example](.env.example) for all required variables.

| Variable | Required | Description |
|---|---|---|
| `DIAL_API_KEY` | ✅ | EPAM DIAL API key |
| `DIAL_API_BASE` | ✅ | EPAM DIAL endpoint URL |
| `DATABASE_URL` | ✅ | PostgreSQL async URL |
| `REDIS_URL` | ✅ | Redis URL |
| `LANGCHAIN_API_KEY` | Optional | LangSmith tracing key |
