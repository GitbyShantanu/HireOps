# HireOps

**Employee Onboarding Workflow & HR KnowledgeOps Backend (`v1`)**

HireOps is a B2B internal employee onboarding platform built step-by-step from a clean FastAPI + PostgreSQL core into a multi-user onboarding workflow engine, HR Policy RAG assistant, and traceable agentic automation system.

---

## Tech Stack (Current `v1` Core)

- **API Framework:** FastAPI (`APIRouter`, dependency injection via `Depends`)
- **Database & ORM:** PostgreSQL + SQLAlchemy 2.0 (`Mapped` / `mapped_column`, `select()`, `SessionLocal`)
- **Validation:** Pydantic v2 (`BaseModel`, `Field`, `EmailStr`, `Literal`, `@field_validator`, `ConfigDict(from_attributes=True)`)
- **Logging & Testing:** Python `logging` (`StreamHandler` + `FileHandler`) & `pytest` (`TestClient` + isolated `hireops_test_db` override)
- **Config:** `python-dotenv` (`.env` / `.env.example`)

---

## Implemented Endpoints (`v1` Core)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | App metadata (`name`, `description`) |
| `GET` | `/health` | Live PostgreSQL connectivity check (`SELECT 1`) |
| `POST` | `/candidates/` | Create candidate (`201 Created`, `409 Conflict` on duplicate email) |
| `GET` | `/candidates/` | List candidates with `limit` & `offset` pagination (`200 OK`) |
| `GET` | `/candidates/{candidate_id}` | Fetch single candidate (`200 OK`, `404 Not Found`) |
| `PUT` | `/candidates/{candidate_id}` | Full candidate replacement (`200 OK`, `404`, `409`) |
| `PATCH` | `/candidates/{candidate_id}` | Partial update using `exclude_unset=True, exclude_none=True` (`200 OK`, `404`, `409`) |
| `DELETE` | `/candidates/{candidate_id}` | Delete candidate (`204 No Content`, `404`) |

---

## Project Structure

```text
HireOps_Backend/
├── src/
│   ├── main.py                     # FastAPI app setup, logging init, table creation & /health check
│   ├── database.py                 # Engine, SessionLocal, Base & get_db() generator
│   ├── config/
│   │   └── logger.py               # StreamHandler + FileHandler logging configuration
│   ├── models/
│   │   └── candidate_model.py      # SQLAlchemy 2.0 Candidate ORM model (with timestamps)
│   ├── schemas/
│   │   └── candidate_schema.py     # Pydantic schemas, Literal enums & input normalizers
│   └── routers/
│       └── candidates.py           # Candidate CRUD routes, logging & SQLAlchemy error handling
├── tests/
│   ├── conftest.py                 # Isolated hireops_test_db fixture & dependency_overrides
│   └── test_candidates.py          # Automated CRUD, validation & error smoke tests
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## Local Setup

1. Create and activate a virtual environment:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Configure environment variables (create `.env` from `.env.example` and set PostgreSQL credentials):
   ```env
   DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/hireops_db
   TEST_DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/hireops_test_db
   ```
4. Run the API server:
   ```powershell
   uvicorn src.main:app --reload
   ```
   Open interactive docs at `http://127.0.0.1:8000/docs`.
5. Run automated tests:
   ```powershell
   pytest -v
   ```

---

## Development Roadmap

- **`v1` (Complete — Core CRUD Baseline):**
  - [x] PostgreSQL + SQLAlchemy 2.0 `candidates` CRUD, `Literal` role/department/status validation, input cleaning, pagination (`limit`/`offset`), `404`/`409`/`500` handling
  - [x] Python `logging` (`StreamHandler` + `logs/hireops.log`) & `pytest` (`TestClient` + isolated `hireops_test_db`) smoke suite (`5 passed`)
- **`v2` (Standalone Backend Workflow Engine + React UI):**
  - Multi-table relational schema (`employees`, `candidates` state machine, `onboarding_tasks` with `ON DELETE CASCADE`), `Alembic` migrations, JWT + Maker-Checker RBAC (`401`/`403`/`409`), GitHub Actions CI + Render CD, minimal `Dockerfile`, & 3-screen React UI
- **`v3` (HR KnowledgeOps RAG):**
  - HR Policy & Onboarding Handbook PDF RAG (`pypdf`/chunking/embeddings, Vector DB metadata isolation, page citations, SSE streaming, 15–20 query eval)
- **`v4` (Autonomous Onboarding Agent):**
  - Plain Python tool-calling loop, IMAP/SMTP email thread handling & escalating reminders, strict JSON retry/fallback, SQL token/latency trace logging & `LangGraph` workflow
