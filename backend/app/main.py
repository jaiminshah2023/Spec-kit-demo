"""FastAPI application: structured logging, correlation IDs, router registration, startup init."""

from __future__ import annotations

import logging
import sys
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import agenda, assistant, experts, health, ideas, scoring, tags, transcripts
from app.db import SessionLocal, init_db
from app.seed import seed

# Built single-page app (frontend/dist) — served by this API so the whole app runs from one
# process. Present only after `npm run build`; in dev/tests its absence is fine.
_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


def _configure_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter('{"level":"%(levelname)s","logger":"%(name)s","msg":"%(message)s"}')
    )
    root = logging.getLogger()
    if not root.handlers:
        root.addHandler(handler)
    root.setLevel(logging.INFO)


_configure_logging()
logger = logging.getLogger("app")

app = FastAPI(title="AI Tech Think Tank Council Platform — Foundation API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def correlation_id_middleware(request: Request, call_next):
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    logger.info("request cid=%s %s %s", correlation_id, request.method, request.url.path)
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("error cid=%s %s %s", correlation_id, request.method, request.url.path)
        raise
    response.headers["X-Correlation-ID"] = correlation_id
    logger.info("response cid=%s status=%s", correlation_id, response.status_code)
    return response


@app.on_event("startup")
def _startup() -> None:
    init_db()
    with SessionLocal() as session:
        seed(session)
    logger.info("startup complete: schema initialized and seeded")


app.include_router(health.router)
app.include_router(ideas.router)
app.include_router(transcripts.router)
app.include_router(scoring.router)
app.include_router(tags.router)
app.include_router(agenda.router)
app.include_router(experts.router)
app.include_router(assistant.router)


# --- Serve the built React SPA (single-process deployment) -----------------------------
if _DIST.exists():
    app.mount("/assets", StaticFiles(directory=_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        # API/docs are matched by earlier routes; anything else is a client-side route → index.html
        if full_path.startswith(("api/", "assets/")) or full_path in {"health", "ready"}:
            raise HTTPException(status_code=404, detail="Not Found")
        index = _DIST / "index.html"
        if index.exists():
            return FileResponse(index)
        raise HTTPException(status_code=404, detail="UI not built")
