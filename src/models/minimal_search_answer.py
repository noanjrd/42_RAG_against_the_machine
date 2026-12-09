"""Models of search results and answers."""
from pydantic import BaseModel
from typing import List
from .minimal_source import MinimalSource


class MinimalSearchResults(BaseModel):
    """The sources retrieved for one question."""

    question_id: str
    question: str
    retrieved_sources: List[MinimalSource]


class MinimalAnswer(MinimalSearchResults):
    """The retrieved sources and the generated answer of a question."""

    answer: str
