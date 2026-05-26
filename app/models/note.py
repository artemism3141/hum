from typing import Optional

from sqlmodel import Field, SQLModel


class Note(SQLModel, table=True):
    __tablename__ = "notes"

    id: Optional[int] = Field(default=None, primary_key=True)
    question_id: int = Field(foreign_key="questions.id")
    submission_id: int = Field(foreign_key="submissions.id")
    team_id: int = Field(foreign_key="teams.id")
    score: Optional[float] = None
    reasoning: Optional[str] = None
