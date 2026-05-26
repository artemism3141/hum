"""
Grading unit tests — no HTTP layer, no DB.

The LLM judge and pipeline worker are tested with mocked OpenAI responses so
the suite runs offline.
"""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.grading.judge import judge_question
from app.grading.schemas import AnswerItem, SubmitRequest


# ── AnswerItem schema ──────────────────────────────────────────────────────────

def test_answer_item_valid():
    item = AnswerItem(
        question=1,
        answer="Paris",
        confidence="high",
        evidence=["files", "execution"],
    )
    assert item.question == 1
    assert item.confidence == "high"
    assert item.evidence == ["files", "execution"]


def test_answer_item_all_confidence_levels():
    for level in ("low", "medium", "high"):
        item = AnswerItem(question=1, answer="x", confidence=level, evidence=[])
        assert item.confidence == level


def test_answer_item_empty_evidence():
    item = AnswerItem(question=1, answer="x", confidence="low", evidence=[])
    assert item.evidence == []


def test_answer_item_invalid_confidence():
    with pytest.raises(Exception):
        AnswerItem(question=1, answer="x", confidence="ultra", evidence=[])


def test_answer_item_invalid_evidence_value():
    with pytest.raises(Exception):
        AnswerItem(question=1, answer="x", confidence="low", evidence=["internet"])


def test_answer_item_question_must_be_int():
    with pytest.raises(Exception):
        AnswerItem(question="not-an-int", answer="x", confidence="low", evidence=[])


# ── SubmitRequest schema ───────────────────────────────────────────────────────

def test_submit_request_minimal():
    req = SubmitRequest(agent_url="http://agent.test/")
    assert req.agent_url == "http://agent.test/"
    assert req.comment is None


def test_submit_request_with_comment():
    req = SubmitRequest(agent_url="http://agent.test/", comment="run #3")
    assert req.comment == "run #3"


def test_submit_request_missing_url():
    with pytest.raises(Exception):
        SubmitRequest()


# ── LLM judge ─────────────────────────────────────────────────────────────────

def _make_openai_response(payload: dict) -> MagicMock:
    """Build a minimal fake OpenAI ChatCompletion response."""
    msg = MagicMock()
    msg.content = json.dumps(payload)
    choice = MagicMock()
    choice.message = msg
    resp = MagicMock()
    resp.choices = [choice]
    return resp


@pytest.mark.asyncio
async def test_judge_returns_score_and_reasoning():
    fake_resp = _make_openai_response({"score": 8.0, "reasoning": "Correct answer."})

    with patch("app.grading.judge.AsyncOpenAI") as MockClient:
        instance = MockClient.return_value
        instance.chat = MagicMock()
        instance.chat.completions = MagicMock()
        instance.chat.completions.create = AsyncMock(return_value=fake_resp)

        score, reasoning = await judge_question(
            question_body="What is the capital of France?",
            question_points=10.0,
            grading_prompt=None,
            answer="Paris",
            confidence="high",
            evidence=["files"],
            openai_base="http://fake",
            openai_key="sk-test",
            openai_model="gpt-4o",
        )

    assert score == 8.0
    assert reasoning == "Correct answer."


@pytest.mark.asyncio
async def test_judge_clamps_score_above_max():
    fake_resp = _make_openai_response({"score": 999.0, "reasoning": "Too generous."})

    with patch("app.grading.judge.AsyncOpenAI") as MockClient:
        instance = MockClient.return_value
        instance.chat.completions.create = AsyncMock(return_value=fake_resp)

        score, _ = await judge_question(
            question_body="Q",
            question_points=10.0,
            grading_prompt=None,
            answer="A",
            confidence="medium",
            evidence=[],
            openai_base="http://fake",
            openai_key="sk-test",
            openai_model="gpt-4o",
        )

    assert score == 10.0


@pytest.mark.asyncio
async def test_judge_clamps_score_below_zero():
    fake_resp = _make_openai_response({"score": -5.0, "reasoning": "Wrong."})

    with patch("app.grading.judge.AsyncOpenAI") as MockClient:
        instance = MockClient.return_value
        instance.chat.completions.create = AsyncMock(return_value=fake_resp)

        score, _ = await judge_question(
            question_body="Q",
            question_points=10.0,
            grading_prompt=None,
            answer="A",
            confidence="low",
            evidence=[],
            openai_base="http://fake",
            openai_key="sk-test",
            openai_model="gpt-4o",
        )

    assert score == 0.0


@pytest.mark.asyncio
async def test_judge_uses_custom_grading_prompt():
    """When a grading_prompt is provided it is passed as the system message."""
    fake_resp = _make_openai_response({"score": 5.0, "reasoning": "ok"})
    custom_prompt = "Be lenient and reward effort."

    with patch("app.grading.judge.AsyncOpenAI") as MockClient:
        instance = MockClient.return_value
        create_mock = AsyncMock(return_value=fake_resp)
        instance.chat.completions.create = create_mock

        await judge_question(
            question_body="Q",
            question_points=10.0,
            grading_prompt=custom_prompt,
            answer="A",
            confidence="medium",
            evidence=[],
            openai_base="http://fake",
            openai_key="sk-test",
            openai_model="gpt-4o",
        )

    call_kwargs = create_mock.call_args
    messages = call_kwargs.kwargs["messages"]
    assert messages[0]["role"] == "system"
    assert messages[0]["content"] == custom_prompt
