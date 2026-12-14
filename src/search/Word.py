"""Query word with its document frequency."""


class Word():
    """A query word used by the BM25 search.

    Attributes:
        word: The word text.
        document_frequency: Number of chunks containing the word.
    """
    def __init__(self, word: str) -> None:
        """Create a word with a document frequency of zero.

        Args:
            word: The word text.
        """
        self.word = word
        self.document_frequency = 0
