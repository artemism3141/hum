from datetime import datetime
from typing import Optional

from sqlalchemy import Column, DateTime
from sqlmodel import Field, SQLModel


class HackathonInfo(SQLModel, table=True):
    __tablename__ = "hackathon_info"

    id: int = Field(default=1, primary_key=True)
    timezone: str = "UTC"
    start_time: Optional[datetime] = Field(
        default=None, sa_column=Column(DateTime(timezone=True))
    )
    end_time: Optional[datetime] = Field(
        default=None, sa_column=Column(DateTime(timezone=True))
    )
    score_max: Optional[float] = None
