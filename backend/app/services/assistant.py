"""Conversational backlog Q&A (blueprint Pillar 3.3 / RAG).

Read-only assistant: retrieves the most relevant ideas and experts for a question and returns
a grounded answer that always cites its sources (constitution V — provenance, no fabrication).
Works offline with a deterministic summary; if an LLM is configured it produces a nicer
narrative over the SAME retrieved context (never inventing beyond it).
"""

from __future__ import annotations

import re

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.expert import Expert, ExpertExpertise
from app.models.idea import Idea
from app.models.tag import IdeaTag, Tag
from app.models.vote import IdeaVote

_STOP = {
    "the", "a", "an", "of", "to", "for", "in", "on", "and", "or", "is", "are", "what",
    "which", "who", "that", "this", "our", "we", "can", "find", "show", "me", "top",
    "with", "about", "how", "do", "i", "you", "summarize", "list",
}


def _tokens(text: str) -> set[str]:
    return {t for t in re.split(r"[^a-z0-9]+", (text or "").lower()) if t and t not in _STOP and len(t) > 2}


def _idea_haystack(session: Session, idea: Idea) -> str:
    tag_names = session.scalars(
        select(Tag.name).join(IdeaTag, IdeaTag.tag_id == Tag.id).where(IdeaTag.idea_id == idea.id)
    ).all()
    return " ".join([idea.title, idea.problem_statement or "", idea.origin_company or "", *tag_names])


def retrieve(session: Session, question: str, *, k_ideas: int = 3, k_experts: int = 2):
    q = _tokens(question)

    idea_hits = []
    for idea in session.scalars(select(Idea)).all():
        overlap = len(q & _tokens(_idea_haystack(session, idea)))
        if overlap:
            votes = session.scalar(
                select(func.count(IdeaVote.id)).where(IdeaVote.idea_id == idea.id)
            )
            idea_hits.append((overlap, idea, int(votes or 0)))
    idea_hits.sort(key=lambda t: (t[0], t[2], t[1].effective_score), reverse=True)

    expert_hits = []
    for e in session.scalars(select(Expert)).all():
        labels = session.scalars(
            select(ExpertExpertise.label).where(ExpertExpertise.expert_id == e.id)
        ).all()
        overlap = len(q & _tokens(" ".join([e.name, e.role, *labels])))
        if overlap:
            expert_hits.append((overlap, e, labels))
    expert_hits.sort(key=lambda t: t[0], reverse=True)

    return idea_hits[:k_ideas], expert_hits[:k_experts]


_GREETINGS = {
    "hi", "hello", "hey", "yo", "hiya", "heya", "hi there", "hello there", "greetings",
    "good morning", "good afternoon", "good evening", "help", "start", "menu",
    "what can you do", "who are you", "what do you do", "thanks", "thank you", "thankyou",
}

_WELCOME = (
    "Hi! I'm the Council Assistant. I can answer questions about the idea backlog and the "
    "expert directory. Try asking:\n"
    "• \"What omnichannel ideas do we have?\"\n"
    "• \"Which ideas are scheduled?\"\n"
    "• \"Find an expert in machine learning.\""
)


def answer(session: Session, question: str) -> dict:
    # Greetings / help / very short inputs get a friendly intro instead of a "no match" reply.
    q_norm = question.strip().lower().rstrip("!?.")
    if q_norm in _GREETINGS or len(q_norm) <= 2:
        return {"answer": _WELCOME, "sources": [], "mode": "grounded"}

    ideas, experts = retrieve(session, question)
    sources: list[dict] = []
    lines: list[str] = []

    if not ideas and not experts:
        return {
            "answer": (
                "I couldn't find anything in the backlog or expert directory matching that. "
                "Try mentioning a domain (e.g. Omnichannel Intelligence), a company, or a topic."
            ),
            "sources": [],
            "mode": "grounded",
        }

    if ideas:
        lines.append("**Relevant backlog ideas:**")
        for _, idea, votes in ideas:
            origin = f" · {idea.origin_company}" if idea.origin_company else ""
            lines.append(
                f"- {idea.title} — score {idea.effective_score:.0f} · {votes} vote(s) · "
                f"stage {idea.stage.value}{origin}"
            )
            sources.append({"type": "idea", "id": idea.id, "title": idea.title})

    if experts:
        lines.append("\n**Suggested experts:**")
        for _, e, labels in experts:
            skills = ", ".join(labels[:3])
            lines.append(f"- {e.name} ({e.role}) — {e.availability.value}; {skills}")
            sources.append({"type": "expert", "id": e.id, "title": e.name})

    deterministic = "\n".join(lines)

    # Optional LLM narrative over the same grounded context (never beyond it).
    from app.services import llm

    narrative = llm.chat(
        f"Question: {question}\n\nGrounded facts (do not add anything beyond these):\n{deterministic}\n\n"
        "Write a concise, helpful answer for a council owner using ONLY the facts above."
    )
    return {
        "answer": narrative or deterministic,
        "sources": sources,
        "mode": "claude" if narrative else "grounded",
    }
