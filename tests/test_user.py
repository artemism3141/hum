"""User router tests — authenticated via get_current_user override."""
import json
from unittest.mock import patch

import pytest

from app.models import Submission
from app.models.enums import SubmissionStatus


def _answer_file(items: list[dict]) -> dict:
    """Build an httpx files= payload from a list of answer dicts."""
    content = json.dumps(items).encode()
    return {"file": ("answers.json", content, "application/json")}


# ── /user/me ───────────────────────────────────────────────────────────────────

async def test_me_returns_user_info(user_client):
    client, user, team = user_client
    r = await client.get("/user/me")
    assert r.status_code == 200
    data = r.json()
    assert data["username"] == "alice"
    assert data["team_name"] == "Alpha"


async def test_me_requires_auth(anon_client):
    r = await anon_client.get("/user/me")
    assert r.status_code == 401


# ── /user/submissions ──────────────────────────────────────────────────────────

async def test_submissions_empty(user_client):
    client, *_ = user_client
    r = await client.get("/user/submissions")
    assert r.status_code == 200
    assert r.json() == []


async def test_submissions_lists_own_only(user_client, db_session, graded_submission):
    client, user, team = user_client
    r = await client.get("/user/submissions")
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 1
    assert data[0]["submission_id"] == graded_submission.submission_id
    assert data[0]["status"] == SubmissionStatus.GRADED


async def test_submissions_ordered_by_date_desc(user_client, db_session, template, user, team):
    # Create two submissions and verify newest-first ordering
    for comment in ["first", "second"]:
        db_session.add(
            Submission(
                user_id=user.id, team_id=team.id, template_id=template.id,
                agent_endpoint="http://a", comment=comment,
                status=SubmissionStatus.GRADED, grade=10.0,
            )
        )
    await db_session.commit()

    client, *_ = user_client
    r = await client.get("/user/submissions")
    data = r.json()
    assert data[0]["comment"] == "second"
    assert data[1]["comment"] == "first"


# ── /user/submit ───────────────────────────────────────────────────────────────

async def test_submit_creates_submission(user_client, template):
    client, user, _ = user_client
    r = await client.post("/user/submit", json={"agent_url": "http://myagent.test/"})
    assert r.status_code == 201
    data = r.json()
    assert data["status"] == SubmissionStatus.STARTING
    assert "submission_id" in data
    assert data["template_id"] == template.id


async def test_submit_with_comment(user_client, template):
    client, *_ = user_client
    r = await client.post(
        "/user/submit",
        json={"agent_url": "http://myagent.test/", "comment": "run #1"},
    )
    assert r.status_code == 201


async def test_submit_round_robin(user_client, db_session, user, team):
    """Each submission for a team cycles through templates in order."""
    from app.models import Template as T

    t1 = T(title="Chall A", repo_url="http://a.com", training=False)
    t2 = T(title="Chall B", repo_url="http://b.com", training=False)
    db_session.add(t1)
    db_session.add(t2)
    await db_session.commit()
    await db_session.refresh(t1)
    await db_session.refresh(t2)

    client, *_ = user_client
    ordered = [t1.id, t2.id, t1.id]

    for expected_tid in ordered:
        r = await client.post("/user/submit", json={"agent_url": "http://agent.test/"})
        assert r.status_code == 201
        data = r.json()
        assert data["template_id"] == expected_tid

        # Cancel so next submit isn't blocked by active-submission guard
        await client.post(f"/user/cancel/{data['submission_id']}")


async def test_submit_no_templates(user_client):
    """Returns 503 when no non-training templates exist."""
    client, *_ = user_client
    r = await client.post("/user/submit", json={"agent_url": "http://myagent.test/"})
    assert r.status_code == 503


async def test_submit_rate_limit_active_submission(user_client, active_submission):
    """A second submit is rejected while a STARTING/PENDING submission exists."""
    client, *_ = user_client
    r = await client.post("/user/submit", json={"agent_url": "http://myagent.test/"})
    assert r.status_code == 429


async def test_submit_allowed_after_cancel(user_client, db_session, active_submission):
    """After the active submission is cancelled, a new submit is accepted."""
    active_submission.status = SubmissionStatus.CANCELED
    db_session.add(active_submission)
    await db_session.commit()

    client, *_ = user_client
    r = await client.post("/user/submit", json={"agent_url": "http://myagent.test/"})
    assert r.status_code == 201


# ── /user/cancel ───────────────────────────────────────────────────────────────

async def test_cancel_active_submission(user_client, active_submission):
    client, *_ = user_client
    r = await client.post(f"/user/cancel/{active_submission.submission_id}")
    assert r.status_code == 200
    assert r.json()["status"] == SubmissionStatus.CANCELED


async def test_cancel_already_graded(user_client, graded_submission):
    """Cancelling a GRADED submission returns 400."""
    client, *_ = user_client
    r = await client.post(f"/user/cancel/{graded_submission.submission_id}")
    assert r.status_code == 400


async def test_cancel_wrong_submission_id(user_client):
    client, *_ = user_client
    r = await client.post("/user/cancel/doesnotexist")
    assert r.status_code == 404


# ── /user/answer ───────────────────────────────────────────────────────────────

async def test_answer_triggers_grading(user_client, active_submission, questions):
    """Posting answers as a file upload puts the submission in PENDING and triggers grading."""
    client, *_ = user_client

    answers = [
        {"question": q.id, "answer": "42", "confidence": "high", "evidence": ["files"]}
        for q in questions
    ]

    with patch("app.routers.user.grade_submission_worker") as mock_worker:
        mock_worker.return_value = None
        r = await client.post(
            f"/user/answer/{active_submission.submission_id}",
            files=_answer_file(answers),
        )

    assert r.status_code == 200
    assert r.json()["status"] == SubmissionStatus.PENDING
    assert mock_worker.called


async def test_answer_invalid_submission_id(user_client, questions):
    client, *_ = user_client
    answers = [{"question": q.id, "answer": "x", "confidence": "low", "evidence": []} for q in questions]
    with patch("app.routers.user.grade_submission_worker"):
        r = await client.post("/user/answer/badid", files=_answer_file(answers))
    assert r.status_code == 404


async def test_answer_rejects_already_graded(user_client, graded_submission, questions):
    """Cannot submit answers to a GRADED submission."""
    client, *_ = user_client
    answers = [{"question": q.id, "answer": "x", "confidence": "low", "evidence": []} for q in questions]
    with patch("app.routers.user.grade_submission_worker"):
        r = await client.post(
            f"/user/answer/{graded_submission.submission_id}",
            files=_answer_file(answers),
        )
    assert r.status_code == 400


async def test_answer_wrong_content_type(user_client, active_submission):
    """Non-JSON content type is rejected with 415."""
    client, *_ = user_client
    r = await client.post(
        f"/user/answer/{active_submission.submission_id}",
        files={"file": ("answers.txt", b"not json", "text/csv")},
    )
    assert r.status_code == 415


# ── /user/answer schema validation ────────────────────────────────────────────

async def test_answer_invalid_confidence(user_client, active_submission):
    client, *_ = user_client
    answers = [{"question": 1, "answer": "x", "confidence": "ultra", "evidence": []}]
    r = await client.post(
        f"/user/answer/{active_submission.submission_id}",
        files=_answer_file(answers),
    )
    assert r.status_code == 422


async def test_answer_invalid_evidence(user_client, active_submission):
    client, *_ = user_client
    answers = [{"question": 1, "answer": "x", "confidence": "low", "evidence": ["internet"]}]
    r = await client.post(
        f"/user/answer/{active_submission.submission_id}",
        files=_answer_file(answers),
    )
    assert r.status_code == 422


async def test_answer_invalid_json(user_client, active_submission):
    """Malformed JSON in the file returns 422."""
    client, *_ = user_client
    r = await client.post(
        f"/user/answer/{active_submission.submission_id}",
        files={"file": ("answers.json", b"not valid json {{{", "application/json")},
    )
    assert r.status_code == 422
