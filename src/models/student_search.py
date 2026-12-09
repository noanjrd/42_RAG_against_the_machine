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


class StudentSearchResults(BaseModel):
    """The search results of a whole dataset."""

    search_results: List[MinimalSearchResults]
    k: int


class StudentSearchResultsAndAnswer(BaseModel):
    """The search results and answers of a whole dataset."""

    search_results: List[MinimalAnswer]
    k: int
