"""Model of a question dataset."""
from pydantic import BaseModel
from typing import List

from .questions import AnsweredQuestion, UnansweredQuestion


class RagDataset(BaseModel):
    """A dataset of questions, answered or not."""

    rag_questions: List[AnsweredQuestion | UnansweredQuestion]
