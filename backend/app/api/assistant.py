"""Conversational backlog Q&A assistant API (blueprint Pillar 3.3)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_session
from app.schemas.assistant import AssistantStatus, ChatRequest, ChatResponse
from app.services import assistant as assistant_service

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, session: Session = Depends(get_session)):
    return assistant_service.answer(session, payload.question)


@router.get("/status", response_model=AssistantStatus)
def status() -> AssistantStatus:
    """Report whether the real LLM is configured (for the UI's AI-mode indicator)."""
    return AssistantStatus(
        configured=settings.llm_available,
        provider=settings.llm_provider,
        model=settings.extraction_model,
    )
