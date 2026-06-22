"""Pytest fixtures: isolated temp SQLite DB per test, seeded; offline LLM stub."""

from __future__ import annotations

import os
import tempfile

# Configure environment BEFORE importing app modules (settings reads env at import).
_TEST_DB = os.path.join(tempfile.gettempdir(), "council_test.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB}"
os.environ["LLM_OFFLINE_STUB"] = "true"
os.environ["ANTHROPIC_API_KEY"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.db import Base, SessionLocal, engine, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS ideas_fts"))
    Base.metadata.drop_all(bind=engine)
    init_db()
    with SessionLocal() as session:
        seed(session)
    yield


@pytest.fixture
def session():
    s = SessionLocal()
    try:
        yield s
    finally:
        s.close()


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


# Convenience role headers
OWNER = {"X-Council-Role": "council_owner"}
VIEWER = {"X-Council-Role": "viewer"}
