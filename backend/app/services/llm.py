"""Thin Claude wrapper for transcript idea extraction (constitution IV/V).

- Model and base URL are environment-configurable so production points at the enterprise
  private-partition endpoint; the public Anthropic API is acceptable only for local dev.
- Uses structured outputs (a JSON schema) so the model returns validated idea records and
  we never fabricate or string-parse.
- When no key is configured (offline/dev/tests), falls back to a deterministic local stub so
  the app and test suite run without network access. The stub is clearly labelled in logs.
"""

from __future__ import annotations

import logging

from app.config import settings

logger = logging.getLogger("app.llm")

# JSON schema the model must conform to (structured outputs).
EXTRACTION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "ideas": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "title": {"type": "string"},
                    "problem_statement": {"type": "string"},
                    "functional_domains": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["title", "problem_statement", "functional_domains"],
            },
        }
    },
    "required": ["ideas"],
}

_SYSTEM = (
    "You extract concrete, conceptual AI/technology ideas from internal meeting transcripts "
    "for a commercial Tech Council. Ignore greetings, scheduling, and procedural chatter. "
    "For each genuine idea return a concise title, a problem/disruption statement, and zero "
    "or more matching commercial functional domains from the provided list. If the transcript "
    "contains no real ideas, return an empty list. Never invent ideas, sources, or details."
)


def _offline_stub(text: str, known_domains: list[str]) -> list[dict]:
    """Deterministic, dependency-free extraction for offline/dev/test use.

    Heuristic: treat sentences/lines that look like idea statements (contain trigger phrases)
    as ideas; skip pure pleasantries. Reproducible for the same input.
    """
    triggers = (
        "we could",
        "what if",
        "idea",
        "use case",
        "opportunity",
        "we should build",
        "propose",
        "leverage",
        "automate",
        "ai",
        "model",
    )
    pleasantries = ("hello", "hi everyone", "good morning", "thanks", "thank you", "let's start",
                    "agenda", "minutes", "see you", "bye")
    ideas: list[dict] = []
    seen: set[str] = set()
    for raw_line in text.replace("\r", "\n").split("\n"):
        line = raw_line.strip(" -•\t")
        if len(line) < 12:
            continue
        low = line.lower()
        if any(p in low for p in pleasantries) and not any(t in low for t in triggers):
            continue
        if not any(t in low for t in triggers):
            continue
        title = line.split(".")[0][:120].strip()
        key = title.lower()
        if not title or key in seen:
            continue
        seen.add(key)
        domains = [d for d in known_domains if d.lower() in low]
        ideas.append(
            {"title": title, "problem_statement": line, "functional_domains": domains}
        )
    return ideas


def chat(prompt: str) -> str | None:
    """Free-form grounded answer for the backlog Q&A assistant.

    Returns None when no LLM is configured so the caller can fall back to its deterministic,
    fully-grounded summary (offline-friendly; keeps data within the configured boundary).
    """
    if not settings.llm_available:
        return None
    try:
        import anthropic

        client_kwargs: dict = {"api_key": settings.anthropic_api_key}
        if settings.anthropic_base_url:
            client_kwargs["base_url"] = settings.anthropic_base_url
        client = anthropic.Anthropic(**client_kwargs)
        resp = client.messages.create(
            model=settings.extraction_model,
            max_tokens=600,
            system=(
                "You are the AI Innovation Council assistant. Answer ONLY from the grounded facts "
                "provided. Never invent ideas, experts, scores, or sources."
            ),
            messages=[{"role": "user", "content": prompt}],
        )
        return next((b.text for b in resp.content if getattr(b, "type", "") == "text"), None)
    except Exception:  # network/key/SDK error → caller uses the deterministic grounded answer
        logger.exception("LLM chat failed; falling back to deterministic answer")
        return None


def extract_ideas(text: str, known_domains: list[str]) -> list[dict]:
    """Return a list of {title, problem_statement, functional_domains} dicts."""
    if not settings.llm_available:
        logger.info("LLM extraction using OFFLINE STUB (no API key / stub enabled)")
        return _offline_stub(text, known_domains)

    # Real Claude call via the Anthropic SDK with structured outputs.
    try:
        import json

        import anthropic  # imported lazily so tests/offline don't require network

        client_kwargs: dict = {"api_key": settings.anthropic_api_key}
        if settings.anthropic_base_url:
            client_kwargs["base_url"] = settings.anthropic_base_url
        client = anthropic.Anthropic(**client_kwargs)
        logger.info(
            "LLM extraction via %s (endpoint=%s)",
            settings.extraction_model,
            settings.anthropic_base_url or "default-anthropic",
        )

        domains_str = ", ".join(known_domains)
        response = client.messages.create(
            model=settings.extraction_model,
            max_tokens=4096,
            system=_SYSTEM,
            output_config={"format": {"type": "json_schema", "schema": EXTRACTION_SCHEMA}},
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"Functional domains to choose from: {domains_str}\n\n"
                        f"Transcript:\n{text}"
                    ),
                }
            ],
        )
        payload_text = next(
            (b.text for b in response.content if getattr(b, "type", "") == "text"), ""
        )
        data = json.loads(payload_text) if payload_text else {"ideas": []}
        return data.get("ideas", [])
    except Exception:  # network/key/SDK error → fall back to the deterministic stub
        logger.exception("LLM extraction failed; falling back to offline stub")
        return _offline_stub(text, known_domains)
