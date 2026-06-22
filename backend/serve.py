"""One-command launcher for the AI Innovation Council app.

Applies database migrations (which create the schema and seed demo data: experts + sample
backlog ideas), then starts the server. FastAPI also serves the built React UI, so the whole
app — UI + API — is available at http://localhost:8000 from this single command:

    python serve.py
"""

from __future__ import annotations

import os

import uvicorn
from alembic import command
from alembic.config import Config


def _migrate() -> None:
    cfg = Config("alembic.ini")
    command.upgrade(cfg, "head")


if __name__ == "__main__":
    try:
        _migrate()
        print("Database ready (migrations applied, demo data seeded).")
    except Exception as exc:  # pragma: no cover - startup convenience
        print(f"Migration step skipped/failed ({exc}); the app will still start.")
    port = int(os.environ.get("PORT", "8000"))
    print(f"Open http://localhost:{port} in your browser.")
    uvicorn.run("app.main:app", host="0.0.0.0", port=port)
