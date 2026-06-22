"""T035 [US2] Unit tests for transcript->idea mapping, dedup, and functional-domain tagging."""

from sqlalchemy import select

from app.models.idea import Idea
from app.models.tag import IdeaTag, Tag
from app.models.transcript import TranscriptStatus, TranscriptSubmission
from app.services import extraction


def _submit(session, text, label="meeting"):
    sub = TranscriptSubmission(
        origin_label=label, raw_text=text, content_hash=extraction.normalize_hash(text)
    )
    session.add(sub)
    session.commit()
    return sub


def test_extracts_ideas_with_source_attribution(session):
    text = (
        "Hello everyone, thanks for joining.\n"
        "What if we automate campaign measurement with an AI model?\n"
        "We could leverage Omnichannel Intelligence to improve field force engagement.\n"
        "Okay, see you next week."
    )
    sub = _submit(session, text)
    created = extraction.process_transcript(session, sub)
    assert len(created) >= 2
    for idea in created:
        assert idea.source_transcript_id == sub.id
    assert sub.status == TranscriptStatus.processed


def test_filler_only_yields_no_ideas(session):
    text = "Hi everyone. Good morning. Thanks. Let's start. See you. Bye."
    sub = _submit(session, text)
    created = extraction.process_transcript(session, sub)
    assert created == []
    assert sub.status == TranscriptStatus.no_ideas_found


def test_functional_domain_tag_assigned(session):
    text = "We could build an AI use case for Omnichannel Intelligence to automate outreach."
    sub = _submit(session, text)
    created = extraction.process_transcript(session, sub)
    assert created, "expected at least one idea"
    idea = created[0]
    tag_ids = session.scalars(select(IdeaTag.tag_id).where(IdeaTag.idea_id == idea.id)).all()
    tag_names = session.scalars(select(Tag.name).where(Tag.id.in_(tag_ids))).all()
    assert "Omnichannel Intelligence" in tag_names


def test_dedup_within_transcript(session):
    line = "What if we leverage an AI model to automate reporting"
    text = f"{line}.\n{line}.\n{line}."
    sub = _submit(session, text)
    created = extraction.process_transcript(session, sub)
    assert len(created) == 1  # identical idea lines deduped


def test_duplicate_submission_detected(session):
    text = "What if we automate campaign measurement with an AI model?"
    sub1 = _submit(session, text)
    extraction.process_transcript(session, sub1)
    dup = extraction.find_duplicate(session, extraction.normalize_hash(text))
    assert dup is not None and dup.id == sub1.id
