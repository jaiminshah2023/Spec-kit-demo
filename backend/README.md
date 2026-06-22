# Council Platform — Backend

FastAPI + SQLite backend for the AI Tech Think Tank Council Platform (foundation slice).

## Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows PowerShell
# source .venv/bin/activate       # macOS/Linux
pip install -r requirements.txt
cp .env.example .env              # then fill in values (optional for offline dev)
```

> **Windows note:** the `anthropic` package contains very long filenames. If `pip install`
> fails with a long-path error, either enable Windows Long Path support, or install without
> it — transcript extraction falls back to a deterministic offline stub when no API key is
> configured (`LLM_OFFLINE_STUB=true`), so the app and tests run fully offline.

## Feature 002 additions

Expert Directory, idea voting, an idea `origin_company` field, a meeting-summary export, and a
**conversational backlog Q&A assistant** (blueprint Pillar 3.3). New endpoints:
`GET/POST /api/experts`, `GET /api/agenda/board`, `POST /api/ideas/{id}/vote`,
`GET /api/agenda/export`, `POST /api/assistant/chat` (grounded, cites sources; works offline).

Migrations: `0002_experts_votes_origin` (seeds 7 experts) and `0003_seed_sample_ideas` (seeds
10 mock backlog ideas across stages, with origins/votes/tags/owners). Run `alembic upgrade head`
to apply — this is what populates the Agenda Board with demo data.

## Database migrations (Alembic)

```bash
alembic upgrade head      # create the full schema + FTS5 index + seed reference data
alembic downgrade base    # drop everything (reversible)
alembic current           # show the applied revision
```

Alembic is wired to the app settings (honors `DATABASE_URL`) and the SQLAlchemy metadata.
The app also calls an idempotent `init_db()` + `seed()` on startup as a dev safety net, so it
runs even if you skip the migration; for migration-managed environments, run `alembic upgrade
head` and treat Alembic as the source of truth.

## Run

```bash
alembic upgrade head              # first time (or rely on startup auto-init in dev)
uvicorn app.main:app --reload     # http://localhost:8000
```

Open `http://localhost:8000/docs` for the interactive OpenAPI UI.

## Test

```bash
pytest          # 49 tests; LLM is mocked/stubbed so the suite is offline & deterministic
```

## LLM configuration

- `EXTRACTION_MODEL` (default `claude-sonnet-4-6`), `ANTHROPIC_API_KEY`, `ANTHROPIC_BASE_URL`.
- **Production must point `ANTHROPIC_BASE_URL` at the enterprise private-partition endpoint**
  (constitution IV — confidential data must not leave the boundary).
- With no key / `LLM_OFFLINE_STUB=true`, extraction uses a deterministic local stub.

## Roles (dev shim)

Send `X-Council-Role: council_owner` (or `viewer`) — scoring-config edits and score overrides
require `council_owner`. Full SSO is out of scope for this slice.

## Notable design choices

- Schema is created via SQLAlchemy `create_all` + an FTS5 virtual table on startup (pragmatic
  alternative to Alembic for local SQLite; models are Alembic-ready).
- Relevancy scoring is a pure, deterministic function — no LLM in the score path (reproducible).
- Every state change / score override is written to an append-only `audit_entries` table.
