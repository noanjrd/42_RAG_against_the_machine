"""Model of a retrieved source."""
from pydantic import BaseModel


class MinimalSource(BaseModel):
    """A character range of a file in the corpus."""

    file_path: str
    first_character_index: int
    last_character_index: int
