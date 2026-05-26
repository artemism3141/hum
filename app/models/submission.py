from datetime import datetime, timezone
from typing import Optional

import shortuuid
from sqlalchemy import Column, DateTime
from sqlmodel import Field, SQLModel

from app.models.enums import SubmissionStatus


class Submission(SQLModel, table=True):
    __tablename__ = "submissions"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id")
    team_id: int = Field(foreign_key="teams.id")
    template_id: int = Field(foreign_key="templates.id")
    agent_endpoint: str
    comment: Optional[str] = None
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    submission_id: str = Field(
        default_factory=shortuuid.uuid, unique=True, index=True
    )
    status: SubmissionStatus = Field(default=SubmissionStatus.STARTING)
    grade: Optional[float] = None
