from typing import Optional

from sqlmodel import Field, SQLModel


class Template(SQLModel, table=True):
    __tablename__ = "templates"

    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    repo_url: str
    training: bool = False
