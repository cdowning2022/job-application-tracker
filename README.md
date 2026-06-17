# Job Application Tracker

A full-stack web app for tracking job applications during a job search. Built
to actually use during my own search — every feature exists because I needed
it. Logs status changes automatically so you build up a history of every
application as it moves through stages.

**Stack:** FastAPI · SQLAlchemy · SQLite · React · Vite · Tailwind · Recharts · pytest

![Screenshot of the list view](docs/screenshot-list.png)

## Features

- **Track applications** with company, role, location, URL, salary, and notes
- **Status lifecycle:** applied → phone screen → interview → offer / rejected / withdrawn / ghosted
- **Automatic timeline** — status changes are auto-logged with timestamps
- **Manual notes** — add free-form events ("recruiter called", "submitted take-home") to any application's timeline
- **Filtering** by status
- **Dashboard** with status breakdown donut chart and stage-funnel bar chart
- **Response rate** and active-applications counters

## Quickstart

You'll need Python 3.10+ and Node.js 18+.

```bash
# Clone
git clone https://github.com/cdowning2022/job-application-tracker.git
cd job-application-tracker

# Backend
python -m venv venv
source venv/bin/activate           # Windows: venv\Scripts\activate
pip install -r backend/requirements.txt
python -m backend.seed             # populate sample data

# Frontend
cd frontend
npm install
cd ..
```

Then run two servers in two terminals:

```bash
# Terminal 1 — backend (from project root)
uvicorn backend.app:app --reload --port 8000

# Terminal 2 — frontend (from frontend/)
cd frontend && npm run dev
```

Open [http://localhost:5173](http://localhost:5173).

API docs are auto-generated at [http://localhost:8000/docs](http://localhost:8000/docs).

## Dashboard view

![Dashboard with charts](docs/screenshot-dashboard.png)

The dashboard reads from an aggregation endpoint (`GET /api/dashboard`) that
returns total count, per-status counts, response rate, and active count in a
single round-trip — no client-side reduction needed.

## Architecture

```
┌─────────────────┐        HTTP / JSON         ┌───────────────────┐
│  React (Vite)   │ ─────────────────────────> │  FastAPI server   │
│  localhost:5173 │                            │  localhost:8000   │
└─────────────────┘                            └────────┬──────────┘
                                                        │
                                                        │ SQLAlchemy ORM
                                                        ▼
                                              ┌───────────────────┐
                                              │   SQLite (file)   │
                                              │   data/jobs.db    │
                                              └───────────────────┘
```

Vite's dev server proxies `/api/*` requests to the FastAPI backend, so the
frontend uses relative URLs and avoids CORS configuration entirely during
development.

### Database schema

Two tables with a one-to-many relationship:

- **`applications`** — one row per job application
- **`timeline_events`** — one row per status change or note (FK to `applications.id`)

The `applications` table has a denormalized `current_status` field for fast
queries. The full history lives in `timeline_events`. Status changes from the
API automatically create a timeline event — the frontend never logs history
manually, which means any client (CLI, future Chrome extension, mobile app)
gets correct behavior for free.

### API design

REST endpoints under `/api`:

| Method | Path | Purpose |
|---|---|---|
| `GET`    | `/api/applications`              | List with optional `?status_filter=` |
| `POST`   | `/api/applications`              | Create — auto-logs initial timeline event |
| `GET`    | `/api/applications/{id}`         | Detail + full timeline |
| `PATCH`  | `/api/applications/{id}`         | Partial update — status changes auto-log |
| `DELETE` | `/api/applications/{id}`         | Cascades to timeline events |
| `POST`   | `/api/applications/{id}/notes`   | Manual timeline event |
| `GET`    | `/api/dashboard`                 | Aggregate stats |
| `GET`    | `/api/health`                    | Liveness check |

Request and response shapes are defined as Pydantic models in
[`backend/schemas.py`](backend/schemas.py), separate from the SQLAlchemy ORM
models in [`backend/models.py`](backend/models.py). This separation means the
API contract can change without forcing a database migration, and vice versa.

## Tests

```bash
python -m pytest -v
```

26 tests covering create / read / update / delete, auto-timeline behavior on
status changes, partial updates, 404 handling, cascading deletes, and the
dashboard aggregation logic. Each test runs against an isolated in-memory
SQLite database via a dependency override — tests never touch your real
job-search data.

## Project structure

```
job-application-tracker/
├── README.md
├── pyproject.toml
├── backend/
│   ├── app.py           # FastAPI application
│   ├── database.py      # SQLAlchemy engine and session factory
│   ├── models.py        # ORM models — Application, TimelineEvent
│   ├── schemas.py       # Pydantic request/response models
│   ├── routes.py        # API endpoints
│   ├── seed.py          # Sample data for demos
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx                # Top-level component, view switching
│   │   ├── api.js                 # Backend client (fetch wrapper)
│   │   └── components/
│   │       ├── ApplicationList.jsx
│   │       ├── ApplicationForm.jsx
│   │       ├── ApplicationDetail.jsx
│   │       ├── Dashboard.jsx
│   │       └── StatusBadge.jsx
│   ├── vite.config.js
│   ├── tailwind.config.js
│   └── package.json
├── tests/
│   └── test_api.py     # 26 pytest tests
└── data/
    └── jobs.db         # SQLite (gitignored)
```

## Design notes

A few decisions worth highlighting:

**Auto-timeline on status changes.** The PATCH endpoint detects when
`current_status` actually changed and creates a TimelineEvent server-side.
Doing this in the backend means *any* client (the React UI, an eventual
Chrome extension, a curl one-liner) automatically gets correct timeline
history without duplicating logic on the client.

**Separated ORM and API models.** SQLAlchemy `Application` is for the database;
Pydantic `ApplicationOut` / `ApplicationCreate` / `ApplicationUpdate` are for the
HTTP contract. They overlap a lot today, but they're free to diverge — e.g. the
API can expose computed fields the database doesn't store, or accept input
shapes that don't map 1:1 to a table row.

**In-memory database for tests.** A `pytest` fixture spins up a fresh
`:memory:` SQLite database per test and overrides FastAPI's `get_db`
dependency. Tests are isolated and fast — the whole suite finishes in under
2 seconds.

**Dev-server proxy instead of CORS.** Vite's `server.proxy` config forwards
`/api/*` calls to the FastAPI backend, so the browser sees same-origin
requests during development. Avoids needing to configure (or debug) CORS
headers until a real production deployment.

## Limitations / future work

- **No auth.** Single-user, local-only. Multi-user would need login + per-user
  row scoping; for a job tracker that nobody else needs to see, this seemed
  like the right tradeoff for v1.
- **No real funnel timing.** The dashboard funnel reads off `current_status`,
  which can't distinguish between "interview, then rejected" and "still in
  interview." A future version could compute the funnel from the
  `timeline_events` table directly.
- **No deploy config.** Runs locally only. Adding Render/Vercel deployment
  would be the obvious next step.
- **No Chrome extension** (yet) — but the REST API was designed so it could
  be added without backend changes. An extension would just POST to
  `/api/applications` when you click "save" on a job listing.

## Why I built this

I needed it for my own job search. Logging applications in a spreadsheet had
two problems: (1) updating a status meant changing one cell, losing the
history; (2) I never actually looked at the spreadsheet because there was no
"dashboard" to motivate looking. Building this fixed both — the timeline keeps
history automatically, and the dashboard makes it satisfying to update.

## Author

**Cole Downing** — Computer Science student at Florida Atlantic University,
graduating August 2026. Currently seeking internships and entry-level roles
in software engineering, ML, or cybersecurity.

[GitHub](https://github.com/cdowning2022) · [LinkedIn](https://www.linkedin.com/in/cole-downing-991309218)
