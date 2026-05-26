from typing import Literal

from pydantic import BaseModel


class AnswerItem(BaseModel):
    question: int
    answer: str
    confidence: Literal["low", "medium", "high"]
    evidence: list[Literal["files", "execution"]]


class SubmitRequest(BaseModel):
    agent_url: str
    comment: str | None = None
