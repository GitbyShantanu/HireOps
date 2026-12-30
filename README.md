# HireOps

**Employee Onboarding Workflow, Maker-Checker Compliance Portal & HR KnowledgeOps (`v2` Live)**

**Live API:** https://hireops-myle.onrender.com  
**Interactive Swagger Docs:** https://hireops-myle.onrender.com/docs

HireOps is a B2B internal employee onboarding platform built commit-by-commit from a clean FastAPI + PostgreSQL core (`v1`) into a multi-user Maker-Checker onboarding workflow engine (`v2`), evolving into an HR Policy RAG assistant (`v3`) and traceable onboarding agent (`v4`).

---

## Tech Stack (`v2` Backend)

- **API Framework:** FastAPI (`APIRouter`, `Depends` RBAC chain, `CORSMiddleware`, global `500` JSON handler)
- **Database & Migrations:** PostgreSQL (Neon serverless in prod) + SQLAlchemy 2.0 (`Mapped`, `selectinload` `N+1` fix, atomic transactions) + `Alembic`
- **Auth & Security:** `bcrypt` password hashing + `PyJWT` (`HS256`, UTC expiry) + `OAuth2PasswordBearer` + `require_role` guards (`401` vs `403` vs `409`)
- **Validation & Logging:** Pydantic v2 (`Literal` enums, `mode="before"` normalizers, `ConfigDict(from_attributes=True)`) + Python `logging`
- **Testing & CI/CD:** `pytest` (`12` integration tests on isolated `hireops_test_db`), `Dockerfile`, GitHub Actions CI (`alembic upgrade head` + `pytest` + `docker build`), deployed on Render

---

## Maker-Checker Access Control (`401` vs `403` vs `409`)

Only internal staff (`HR_ADMIN` and `MANAGER`) hold accounts in `employees` (seeded via `seed_employees.py`; no public `/register` endpoint). Candidates never log in.

| Role | What They Can Do | Blocked With |
|---|---|---|
| Unauthenticated | `GET /`, `GET /health`, `POST /auth/login` | `401` on all protected routes |
| `HR_ADMIN` | Manage `/employees/`, full CRUD on `/candidates/`, advance candidate status (`COMPLETED` only when all 3 tasks are done) | `403` on `PATCH /tasks/{task_id}`, `409` if advancing to `COMPLETED` with pending tasks |
| `MANAGER` | Read candidates & tasks **in own department only**, toggle `PATCH /tasks/{task_id}` (`is_done`) | `403` on `/employees/`, `403` on `/candidates/` writes & cross-dept reads/tasks, `409` if modifying tasks after candidate is `COMPLETED` |

---

## Implemented Endpoints (`v2`)

| Method | Endpoint | Auth / Access | Description |
|---|---|---|---|
| `GET` | `/` | Public | App metadata (`name`, `description`) |
| `GET` | `/health` | Public | Live PostgreSQL connectivity check (`SELECT 1`) |
| `POST` | `/auth/login` | Public | Verify `bcrypt` password & issue JWT Bearer token (`OAuth2PasswordRequestForm`) |
| `GET` | `/auth/me` | Staff (`401`) | Return current authenticated employee profile |
| `POST` | `/employees/` | `HR_ADMIN` (`403`) | Create `HR_ADMIN` / `MANAGER` staff account (`409` on duplicate email) |
| `GET` | `/employees/` | `HR_ADMIN` (`403`) | List all internal staff accounts |
| `POST` | `/candidates/` | `HR_ADMIN` (`403`) | Create candidate + atomically insert `3` default `onboarding_tasks` (`201`, `409` duplicate email) |
| `GET` | `/candidates/` | Staff (`401`) | Paginated `{total, limit, offset, items}` with `?status=`, `?department=`, `MANAGER` dept lock & `selectinload(tasks)` |
| `GET` | `/candidates/{candidate_id}` | Staff (`401`) | Fetch candidate + tasks (`403` cross-dept for `MANAGER`, `404` if missing) |
| `PATCH` | `/candidates/{candidate_id}` | `HR_ADMIN` (`403`) | Partial update + `409` gate blocking `COMPLETED` while tasks remain undone |
| `DELETE` | `/candidates/{candidate_id}` | `HR_ADMIN` (`403`) | Delete candidate (`ON DELETE CASCADE` removes child tasks, `204`) |
| `PATCH` | `/tasks/{task_id}` | `MANAGER` (`403`) | Own-dept task toggle (`updated_by_id`, UTC `completed_at` / `None` reset, `409` if candidate already `COMPLETED`) |

---

## Project Structure

```text
HireOps_Backend/
├── .github/workflows/ci.yml        # GitHub Actions: Postgres 17 + Alembic + pytest + docker build
├── alembic/
│   ├── env.py                      # Loads .env DATABASE_URL + src.models Base.metadata
│   └── versions/
│       └── 0001_initial_v2_schema.py  # Baseline migration: employees, candidates, onboarding_tasks
├── src/
│   ├── main.py                     # FastAPI app, logging, CORSMiddleware, global 500 handler & routers
│   ├── database.py                 # SQLAlchemy 2.0 engine, SessionLocal, Base & get_db()
│   ├── security.py                 # bcrypt hashing, PyJWT HS256 tokens, get_current_employee & require_role
│   ├── config/logger.py            # StreamHandler + FileHandler logging setup
│   ├── models/                     # Employee, Candidate & OnboardingTask ORM models (1:N CASCADE)
│   ├── schemas/                    # Pydantic v2 schemas (employee, candidate, task)
│   └── routers/                    # auth, employees, candidates & tasks routes
├── tests/
│   ├── conftest.py                 # Isolated hireops_test_db fixture & HR/Manager auth header fixtures
│   ├── test_candidates.py          # Candidate CRUD, normalization, atomic 3 tasks & pagination envelope
│   └── test_rbac_v2.py             # Auth 401, Maker-Checker 403, cross-dept 403, 409 gates & CORS
├── seed_employees.py               # Idempotent staff seeding script (HR_ADMIN + demo MANAGER)
├── Dockerfile                      # python:3.12-slim container running alembic upgrade head && uvicorn
├── .dockerignore
├── alembic.ini
├── requirements.txt
└── .env.example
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
3. Copy `.env.example` to `.env` and fill local PostgreSQL URLs, JWT secret, and seed credentials.
4. Apply database migrations & seed demo staff (`HR_ADMIN` + `MANAGER`):
   ```powershell
   alembic upgrade head
   python seed_employees.py
   ```
5. Run the API server:
   ```powershell
   uvicorn src.main:app --reload
   ```
   Open interactive docs at `http://127.0.0.1:8000/docs`.
6. Run automated tests:
   ```powershell
   python -m pytest -v
   ```

---

## Development Roadmap

- **`v1` (Complete — `git tag v1`):**
  - [x] Single-table PostgreSQL + SQLAlchemy 2.0 `candidates` CRUD, validation, pagination, logging & smoke `pytest` (`5 passed`)
- **`v2` (Backend Complete & Live on Render — Next: React UI):**
  - [x] 3-table relational schema (`employees`, `candidates`, `onboarding_tasks`), `Alembic` migrations, `selectinload` `N+1` fix & paginated `{total, limit, offset, items}`
  - [x] JWT (`bcrypt` + `PyJWT`) + Maker-Checker RBAC (`401`/`403`/`409`), `CORSMiddleware`, global `500` handler & `12`-test `pytest` suite
  - [x] Minimal `Dockerfile`, GitHub Actions CI & Live Render + Neon PostgreSQL deployment
  - [ ] Minimal 3-screen React + Vite frontend (`/login`, `/`, `/employees`)
- **`v3` (HR KnowledgeOps RAG):**
  - HR Policy & Onboarding Handbook PDF RAG (`pypdf`/chunking/embeddings, `pgvector`/Chroma metadata isolation, page citations, `async` SSE streaming, 15–20 query eval)
- **`v4` (Autonomous Onboarding Agent):**
  - Plain Python tool-calling loop, outbound email & `/agent/inbound-reply` thread simulator, strict JSON retry/fallback, SQL `agent_runs` traces & `LangGraph` comparison
