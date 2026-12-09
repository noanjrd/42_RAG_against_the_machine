"""Models of the dataset questions."""
from pydantic import BaseModel, Field
from .minimal_source import MinimalSource
from typing import List
import uuid


class UnansweredQuestion(BaseModel):
    """A question without its expected answer."""

    question_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    question: str


class AnsweredQuestion(UnansweredQuestion):
    """A question with its expected sources and answer."""

    sources: List[MinimalSource]
    answer: str
