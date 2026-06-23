# Multi-Agent SDLC Platform

> **In simple words:** You describe what software you want to build. This platform uses AI to automatically write the requirements, design the system, generate source code, test it, review it, and document it — like having a full software team powered by AI.

---

## What Problem Does This Solve?

Building software normally requires many different people:

| Person | What they do |
|---|---|
| Business Analyst | Gathers requirements, writes user stories |
| Software Architect | Designs the system, chooses the tech stack |
| Developer | Writes the actual code |
| QA Engineer | Writes and runs tests |
| Code Reviewer | Reviews code quality and security |
| Technical Writer | Writes documentation and guides |

**This platform replaces all of that automatically.** You just describe what you want to build — the AI handles the rest.

---

## The Big Picture — How It Flows

```
  You type: "Build a Todo REST API with CRUD and PostgreSQL"
                            │
                            ▼
             ┌──────────────────────────┐
             │      Coordinator         │  ← No AI. Just plans the work.
             │  Creates execution plan  │
             └────────────┬─────────────┘
                          │
                          ▼
             ┌──────────────────────────┐
             │       Analysis Agent     │  ← AI: 1 call
             │  Requirements + Design   │    Replaces: BA + Architect
             └────────────┬─────────────┘
                          │
                          ▼
             ┌──────────────────────────┐
             │       Coding Agent       │  ← AI: 1 call
             │   Generates source code  │    Replaces: Developer
             └────────────┬─────────────┘
                          │
                          ▼
             ┌──────────────────────────┐
             │       Quality Agent      │  ← AI: 1 call
             │   Tests + Code Review    │    Replaces: QA + Reviewer
             └────────────┬─────────────┘
                          │
              ┌───────────┴────────────┐
              │                        │
       Score ≥ 7                   Score < 7
       (Approved)                 (Rejected)
              │                        │
              │                        ▼
              │             ┌──────────────────┐
              │             │  Coding Agent     │
              │             │  (retry, max ×2)  │
              │             └────────┬──────────┘
              │                      │
              └──────────┬───────────┘
                         │
                         ▼
             ┌──────────────────────────┐
             │   Documentation Agent    │  ← AI: 1 call
             │  README + API Docs       │    Replaces: Tech Writer
             └────────────┬─────────────┘
                          │
                          ▼
             ┌──────────────────────────┐
             │      Summary Service     │  ← No AI. Builds final report.
             └──────────────────────────┘
                          │
                          ▼
          Complete project output (code + docs + tests)
```

---

## What Each Agent Does

### 1. Coordinator *(Python only — no AI)*
Acts like a project manager. Plans the 5 steps. Does not call any AI — purely Python logic.

**Output:** Execution plan, shared state setup

---

### 2. Analysis Agent *(1 AI call)*
Merges two roles: Business Analyst + Software Architect. One AI call produces both.

**Output:**
- User Stories — *"As a user, I want to create a todo item"*
- Acceptance Criteria — how we know the feature is done
- Functional Requirements — what the system must do
- Non-Functional Requirements — performance, security, scalability
- System Architecture — how all components connect
- API Endpoints — list of all REST routes (e.g. `GET /todos`, `POST /todos`)
- Database Schema — tables, columns, data types
- Folder Structure — how to organise the project files
- Tech Stack — which libraries and frameworks to use

---

### 3. Coding Agent *(1 AI call)*
Acts like a Senior Developer. Reads the analysis and writes real code.

**Output:**
- Full source code files (`main.py`, `models.py`, `routes.py`, etc.)
- Project folder structure
- `requirements.txt` with all dependencies
- Setup and run instructions

---

### 4. Quality Agent *(1 AI call)*
Merges two roles: QA Engineer + Code Reviewer. One AI call produces both.

**Output:**
- Unit tests (pytest test cases)
- Integration tests
- Edge case tests
- Code review feedback
- Security review (checks for common vulnerabilities)
- Performance recommendations
- Quality score from **1 to 10**
- **Approve or Reject decision**

> **Quality Gate:** If the score is below 7, the code goes back to the Coding Agent for improvements (up to 2 retries). This ensures the final code meets a minimum quality bar.

---

### 5. Documentation Agent *(1 AI call)*
Acts like a Technical Writer.

**Output:**
- README file for the generated project
- Step-by-step setup guide
- Full API documentation
- Real usage examples with code

---

### 6. Summary Service *(Python only — no AI)*
Collects everything from all agents and builds one structured final report. No AI needed — pure Python aggregation.

**Output:** A single JSON object with all sections: requirements, architecture, code, quality, and docs.

---

## AI Call Efficiency

```
Before (6 separate agents):   6 AI calls per workflow  — slow and expensive
After  (5 optimised agents):  4 AI calls per workflow  — 33% cheaper and faster

  Requirement Agent ─┐
                     ├── merged ──► Analysis Agent  (1 AI call)
  Design Agent      ─┘

  Testing Agent ────┐
                    ├── merged ──► Quality Agent    (1 AI call)
  Review Agent ─────┘

  Coordinator ──────────────────► Python only       (0 AI calls)
  Summary ──────────────────────► Python only       (0 AI calls)
```

---

## Tech Stack

| What | Tool | Why it was chosen |
|---|---|---|
| **API Server** | FastAPI | Fast, modern Python web framework |
| **AI Orchestration** | LangGraph | Runs agents as a state machine — like a flowchart that executes |
| **AI Model** | EPAM DIAL (`gpt-4o`) | Enterprise AI gateway, OpenAI-compatible |
| **LLM Library** | LangChain | Python SDK to talk to AI models with structured output |
| **Database** | PostgreSQL | Stores all workflow history permanently |
| **Cache** | Redis | If the same request is sent again, returns the cached answer instantly (no repeat cost) |
| **Retry Logic** | tenacity | If an AI call fails, retries automatically up to 3 times with backoff |
| **Data Validation** | Pydantic v2 | Ensures AI output matches expected schema |
| **Logging** | structlog | Structured JSON logs, easy to read in production |
| **Migrations** | Alembic | Manages database schema changes safely |
| **Containers** | Docker Compose | Runs the full stack locally with one command |

---

## Project Folder Structure

```
multi-agent-sdlc/
│
├── app/                              ← All application code
│   ├── agents/
│   │   ├── coordinator_agent.py      ← Step 1: Plan work (no AI)
│   │   ├── analysis_agent.py         ← Step 2: Requirements + Design
│   │   ├── coding_agent.py           ← Step 3: Generate code
│   │   ├── quality_agent.py          ← Step 4: Tests + Review
│   │   └── documentation_agent.py    ← Step 5: Write docs
│   │
│   ├── graph/
│   │   ├── workflow.py               ← Full pipeline: connects all 5 nodes
│   │   ├── nodes.py                  ← One function per agent node
│   │   ├── edges.py                  ← Quality gate logic (approve or retry)
│   │   └── state.py                  ← Shared data passed between agents
│   │
│   ├── services/
│   │   ├── workflow_service.py       ← Runs pipeline + saves to database
│   │   ├── summary_service.py        ← Builds final report (no AI)
│   │   └── llm/
│   │       ├── llm_service.py        ← Wraps AI calls with cache + retry
│   │       └── dial_provider.py      ← Connects to EPAM DIAL
│   │
│   ├── api/v1/routes/                ← HTTP endpoints (what the caller hits)
│   ├── models/                       ← Database table definitions (ORM)
│   ├── schemas/                      ← Pydantic shapes for request/response
│   ├── repositories/                 ← All database read/write logic
│   ├── infrastructure/               ← DB connection, Redis client, logger
│   └── core/                         ← Constants, error handling, security
│
├── tests/
│   ├── unit/test_agents.py           ← 45 unit tests for all agents
│   └── agents/test_requirement_agent.py  ← 10 detailed Analysis Agent tests
│
├── migrations/                       ← Database migration scripts
├── docker-compose.yml                ← Defines all 4 services
├── docker/Dockerfile                 ← Builds the API container
└── pyproject.toml                    ← Python dependencies
```

---

## Database — 3 Tables Created Automatically

```
workflows
─────────────────────────────────────
  id              UUID (primary key)
  user_requirement  text
  status          pending | running | completed | failed
  summary_output  JSON (full final report)
  created_at      timestamp
  updated_at      timestamp
        │
        │ one workflow has many executions
        ▼
agent_executions
─────────────────────────────────────
  id              UUID
  workflow_id     → workflows.id
  agent_name      e.g. "analysis_agent"
  status          pending | running | completed | failed
  input_data      JSON
  output_data     JSON
  execution_time_ms  integer
  error_message   text (if failed)

audit_logs
─────────────────────────────────────
  id              UUID
  workflow_id     → workflows.id
  event_type      text
  details         JSON
  created_at      timestamp
```

---

## Quick Start

### Requirements
- Docker Desktop (must be running)
- An EPAM DIAL API key

---

### Step 1 — Configure

```bash
cp .env.example .env
```

Edit `.env` and fill in these values:

```env
DIAL_API_KEY=your_key_here
DIAL_API_BASE=https://ai-proxy.lab.epam.com/openai
DIAL_MODEL=gpt-4o
DIAL_API_VERSION=2024-02-01
DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/sdlc_db
REDIS_URL=redis://redis:6379
```

---

### Step 2 — Start all services

```bash
docker compose up -d
```

This starts 4 containers:

| Service | Purpose | Address |
|---|---|---|
| `sdlc_api` | The FastAPI application | http://localhost:8001 |
| `postgres` | PostgreSQL database | localhost:5433 |
| `redis` | Cache server | localhost:6380 |
| `pgadmin` | Database browser UI | http://localhost:5051 |

---

### Step 3 — Confirm it is running

```bash
curl http://localhost:8001/api/v1/health
```

Expected response: `{"status": "healthy", "version": "0.1.0"}`

Or open **http://localhost:8001/docs** in your browser — you will see the interactive Swagger UI.

---

### Step 4 — Run a workflow

```bash
curl -X POST http://localhost:8001/api/v1/workflows \
  -H "Content-Type: application/json" \
  -d '{"user_requirement": "Build a Todo REST API using FastAPI with CRUD operations and PostgreSQL."}'
```

> This takes **2 to 5 minutes**. The AI is generating a full project — requirements, code, tests, and docs.

---

### Step 5 — Understand the response

When the workflow finishes, you get a JSON response like this:

```json
{
  "id": "d445142f-07b2-4d68-ad20-bd87c7424f63",
  "status": "completed",
  "agent_executions": [
    { "agent_name": "coordinator_agent",   "status": "completed" },
    { "agent_name": "analysis_agent",      "status": "completed" },
    { "agent_name": "coding_agent",        "status": "completed" },
    { "agent_name": "quality_agent",       "status": "completed" },
    { "agent_name": "documentation_agent", "status": "completed" }
  ],
  "summary_output": {
    "project_overview":      "A Todo REST API built with FastAPI...",
    "requirements_summary":  { "user_stories": [...], "functional_requirements": [...] },
    "architecture_summary":  { "api_endpoints": 5, "tech_stack": [...] },
    "code_summary":          { "files_generated": 11, "dependencies": [...] },
    "quality_summary":       { "overall_score": 7, "approved": true, "unit_test_files": 1 },
    "documentation_summary": { "readme_generated": true, "api_docs_generated": true }
  }
}
```

**What each field means:**

| Field | What it tells you |
|---|---|
| `status` | `completed` means everything worked |
| `agent_executions` | Each agent's run status — all should be `completed` |
| `project_overview` | One paragraph summary of what was built |
| `architecture_summary.api_endpoints` | Number of REST endpoints designed |
| `code_summary.files_generated` | Number of source code files generated |
| `quality_summary.overall_score` | Code quality score from 1 (bad) to 10 (excellent) |
| `quality_summary.approved` | `true` means the code passed the quality gate |
| `documentation_summary` | Which docs were generated |

---

## API Endpoints

| Method | Path | What it does |
|---|---|---|
| `GET` | `/api/v1/health` | Check if the API is running |
| `POST` | `/api/v1/workflows` | Start a new SDLC workflow |
| `GET` | `/api/v1/workflows/{id}` | Get a specific workflow by its ID |
| `GET` | `/api/v1/workflows?limit=10` | List all past workflows |
| `GET` | `/api/v1/agents` | List all available agent names |

**Try them all in the browser:** http://localhost:8001/docs

---

## Running Tests

```bash
# Run all 55 unit tests
pytest tests/unit/test_agents.py tests/agents/test_requirement_agent.py -v

# Run with HTML coverage report
pytest tests/ --cov=app --cov-report=html
# Then open htmlcov/index.html in your browser
```

| Test Group | Count | What is tested |
|---|---|---|
| CoordinatorAgent | 6 | Execution plan, state initialisation |
| AnalysisAgent | 7 | Requirements + architecture output |
| CodingAgent | 5 | Code file generation |
| QualityAgent | 6 | Scoring, approve/reject logic |
| DocumentationAgent | 5 | README, API docs, setup guide |
| SummaryService | 10 | Report aggregation |
| Quality Gate Edge | 6 | Routing: approve → docs, reject → recode |
| Analysis Behaviour | 10 | Detailed analysis agent edge cases |
| **Total** | **55** | All passing |

---

## Local Development (without Docker for the API)

If you want to run and edit the API directly on your machine:

```bash
# Create a virtual environment
python -m venv .venv
source .venv/bin/activate      # macOS / Linux
.venv\Scripts\activate         # Windows

# Install all dependencies
pip install -e ".[dev]"

# Still need PostgreSQL and Redis — run only these in Docker
docker compose up postgres redis -d

# Apply database migrations
alembic upgrade head

# Start the API server (auto-restarts when you edit code)
uvicorn app.main:app --reload --port 8001
```

---

## Troubleshooting

| Problem | What to do |
|---|---|
| `Connection refused` on port 8001 | Run `docker compose up -d` first |
| Workflow stays at `running` | Check logs: `docker logs sdlc_api --tail 50` |
| `DIAL_API_KEY` error | Check your `.env` file has the correct key |
| Score always low (< 7) | Normal for some projects — the pipeline retries coding twice, then passes automatically |
| Database error on startup | Run `docker compose down -v` then `docker compose up -d` to reset the database |

---

## Environment Variables

| Variable | Required | Default | What it does |
|---|---|---|---|
| `DIAL_API_KEY` | Yes | — | Your EPAM DIAL API key |
| `DIAL_API_BASE` | Yes | — | DIAL endpoint URL |
| `DIAL_MODEL` | Yes | — | AI model to use (e.g. `gpt-4o`) |
| `DIAL_API_VERSION` | Yes | — | Azure API version (e.g. `2024-02-01`) |
| `DATABASE_URL` | Yes | — | PostgreSQL connection string |
| `REDIS_URL` | Yes | — | Redis connection string |
| `DIAL_MAX_RETRIES` | No | `3` | How many times to retry a failed AI call |
| `CACHE_TTL` | No | `3600` | How long to cache AI responses (seconds) |
| `LANGCHAIN_API_KEY` | No | — | Enables LangSmith tracing (optional) |
