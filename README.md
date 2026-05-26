# Leaderboard

Hackathon leaderboard API built with FastAPI, SQLModel, and PostgreSQL.

## Features

- Team & user management
- Multi-template challenge support with per-question LLM grading
- Submission rate limiting (1 per hour, 1 active at a time)
- Async grading pipeline via `ProcessPoolExecutor`
- Automatic stale submission cleanup (background task)
- Public leaderboard: best submission grade + team bonuses

## Requirements

- Python 3.12
- PostgreSQL
- [Poetry](https://python-poetry.org/)

## Setup

```bash
# 1. Clone and enter the project
git clone <repo-url> && cd leaderboard

# 2. Install dependencies
poetry install

# 3. Copy and fill in environment variables
cp .env.example .env
$EDITOR .env

# 4. Run the API
poetry run uvicorn app.main:app --reload
```

Tables are created automatically on first startup.

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `DATABASE_URL` | ✅ | — | PostgreSQL connection string (`postgresql+asyncpg://...`) |
| `ADMIN_API_KEY` | ✅ | `changeme` | Secret key for all `/admin` endpoints (`X-API-Key` header) |
| `OPENAI_API_KEY` | ✅ | — | API key for the LLM judge |
| `OPENAI_API_BASE` | — | `https://api.openai.com/v1` | Base URL — use this to point to a custom or self-hosted endpoint |
| `OPENAI_MODEL` | — | `gpt-4o` | Model used for LLM-as-a-judge grading |

## Example `.env`

```env
DATABASE_URL=postgresql+asyncpg://leaderboard:secret@localhost:5432/leaderboard
ADMIN_API_KEY=my-super-secret-admin-key

OPENAI_API_KEY=sk-...
OPENAI_API_BASE=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o
```

## API Overview

### Public — no auth

| Method | Path | Description |
|---|---|---|
| `GET` | `/public/leaderboard` | Sorted leaderboard (best grade + bonuses) |
| `GET` | `/public/hackathon` | Hackathon start/end time and max score |

### User — `X-User-Id: <id>` header

| Method | Path | Description |
|---|---|---|
| `GET` | `/user/me` | Current user info (username, team) |
| `GET` | `/user/submissions` | All submissions for the current user |
| `POST` | `/user/submit` | Create a submission (`agent_url`, `comment`) |
| `POST` | `/user/answer/{submission_id}` | Agent posts computed answers (triggers grading) |
| `POST` | `/user/cancel/{submission_id}` | Cancel an active submission |

**Rate limits on `/user/submit`:**
- Only one `starting` or `pending` submission at a time → 429
- One non-cancelled submission per rolling 1-hour window → 429

### Admin — `X-API-Key: <key>` header

CRUD for: `/admin/teams`, `/admin/users`, `/admin/templates`, `/admin/questions`, `/admin/bonuses`, `/admin/hackathon`

Notable endpoints:
- `POST /admin/users/{id}/team` — assign a user to a team
- `PUT /admin/hackathon` — upsert hackathon configuration

Full interactive docs available at `/docs` once the server is running.

## Answer Payload

When the candidate agent calls `POST /user/answer/{submission_id}` it must post a JSON array:

```json
[
  {
    "question": 1,
    "answer": "42",
    "confidence": "high",
    "evidence": ["files", "execution"]
  }
]
```

| Field | Type | Values |
|---|---|---|
| `question` | `int` | Question ID from the template |
| `answer` | `string` | Free-text answer |
| `confidence` | `string` | `low` · `medium` · `high` |
| `evidence` | `string[]` | Any of `files`, `execution` |

Grading runs asynchronously in a subprocess. Submission status progresses: `starting → pending → graded` (or `canceled`).

## Docker

### Create the network (once)

```bash
docker network create leaderboard
```

### Start all services

```bash
docker compose up -d
```

The `leaderboard` service waits for Postgres to pass its healthcheck before starting, so the app won't crash on a cold boot.

`DATABASE_URL` in `compose.yml` overrides whatever is in your `.env` — the `postgres` hostname resolves automatically inside the Docker network, so no extra configuration is needed.

The `postgres_data` volume persists DB state across restarts and `docker compose down`.

---

## Running Tests

```bash
# No database required — tests use SQLite in-memory
poetry run pytest -v
```

## Auth Note

User authentication currently uses a plain `X-User-Id` integer header. Replace `get_current_user` in `app/deps.py` with your JWT / OAuth2 implementation before going to production.
