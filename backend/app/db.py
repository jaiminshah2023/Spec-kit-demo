"""SQLAlchemy engine/session + SQLite FTS5 setup and schema init.

Pragmatic deviation (documented): instead of full Alembic ceremony, schema is created via
SQLAlchemy ``create_all`` plus an FTS5 virtual table and sync triggers. This keeps the
local SQLite app runnable immediately. The Alembic framework can wrap this later without
changing the models.
"""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


def _make_engine(url: str):
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, future=True)


engine = _make_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)


@event.listens_for(engine, "connect")
def _enable_sqlite_fk(dbapi_conn, _record):  # pragma: no cover - driver hook
    cur = dbapi_conn.cursor()
    cur.execute("PRAGMA foreign_keys=ON")
    cur.close()


def get_session() -> Iterator[Session]:
    """FastAPI dependency yielding a session."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


# --- FTS5 search index over ideas ------------------------------------------------------

_FTS_SETUP = [
    """
    CREATE VIRTUAL TABLE IF NOT EXISTS ideas_fts USING fts5(
        idea_id UNINDEXED, title, problem_statement, tags
    );
    """,
]


def setup_fts(conn) -> None:
    for stmt in _FTS_SETUP:
        conn.execute(text(stmt))


def reindex_idea(conn, idea_id: str, title: str, problem_statement: str, tags: str) -> None:
    """Upsert one idea into the FTS index (service-layer keeps it in sync)."""
    conn.execute(text("DELETE FROM ideas_fts WHERE idea_id = :id"), {"id": idea_id})
    conn.execute(
        text(
            "INSERT INTO ideas_fts (idea_id, title, problem_statement, tags) "
            "VALUES (:id, :title, :problem, :tags)"
        ),
        {"id": idea_id, "title": title, "problem": problem_statement, "tags": tags},
    )


def init_db() -> None:
    """Create all tables + FTS index. Import models so they register on Base.metadata."""
    from app import models  # noqa: F401  (ensures models are imported)

    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        setup_fts(conn)
