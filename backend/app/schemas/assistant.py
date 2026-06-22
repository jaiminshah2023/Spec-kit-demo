from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class ChatSource(BaseModel):
    type: str
    id: str
    title: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[ChatSource] = Field(default_factory=list)
    # which engine produced this answer: "claude" (LLM) or "grounded" (deterministic)
    mode: str = "grounded"


class AssistantStatus(BaseModel):
    configured: bool   # an LLM key is set and the stub is off
    provider: str
    model: str
