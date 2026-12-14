"""Helpers shared by indexing, searching and answering."""
import re
import keyword
from typing import Any

STOPWORDS = {
    # articles, prepositions, conjunctions
    "a", "an", "the", "of", "to", "in", "on", "at", "by", "for", "with",
    "from",
    "as", "into", "about", "and", "or", "but", "if", "than", "then", "so",
    # verbs "be/do/have" and modals
    "is", "are", "was", "were", "be", "been", "being", "am",
    "do", "does", "did", "have", "has", "had",
    "can", "could", "will", "would", "should", "may", "might", "must",
    # pronouns and determiners
    "i", "you", "he", "she", "it", "we", "they", "me", "my", "your", "its",
    "this", "that", "these", "those", "there", "here", "some", "any",
    # question words
    "what", "which", "who", "whom", "where", "when", "why", "how"
}


def split_evey_n_character(max_chunk_size: int, text: str) -> list[str]:
    """Split a text into consecutive pieces of fixed length.

    Args:
        max_chunk_size: Length of each piece (the last one may be shorter).
        text: Text to split.

    Returns:
        The list of pieces, in order.
    """
    n = len(text)
    splitted_text = [text[i: i + max_chunk_size]
                     for i in range(0, n, max_chunk_size)]
    return splitted_text


def stem(word: str) -> str:
    """Remove a simple English suffix (s, ed, ing) from a word.

    Args:
        word: Lowercase word.

    Returns:
        The word without its first matching suffix.
    """
    for end in ['s', "ed", "ing"]:
        if word.endswith(end):
            word = word[:-len(end)]
            return word
    return word


def remove_stopwords(words: list[str]) -> list[str]:
    """Normalize tokens and drop stopwords and punctuation.

    Removes the leading BPE space marker of tokens and replaces accented
    characters (e, e, a with accents) by their ASCII equivalent.

    Args:
        tokens: Tokens produced by the tokenizer.

    Returns:
        The normalized tokens that are not empty nor stopwords.
    """
    result: list[str] = []
    for word in words:
        new_word = word.replace('é', 'e')
        new_word = new_word.replace('è', 'e')
        new_word = new_word.replace('à', 'a')
        new_word = stem(new_word)
        if new_word and new_word not in STOPWORDS:
            result.append(new_word)
    return result


def add_identifiers(content: str) -> list[str]:
    """Extract lowercase code identifiers from a source text.

    Python keywords are ignored. Each identifier is kept whole and also
    split on underscores (my_var gives my_var, my, var).

    Args:
        content: Source code or text to scan.

    Returns:
        The list of identifiers and identifier parts (duplicates kept).
    """
    identifiers = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", content)
    identifiers = [t for t in identifiers if not keyword.iskeyword(t)]
    new = []
    for identifier in identifiers:
        identifier = identifier.lower()
        new.append(identifier)
        splitted = identifier.split('_')
        new += [el for el in splitted if el]
    return new


def remove_touching(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge consecutive sources that are adjacent in the same file.

    Two sources are merged when the second starts at most 10 characters
    after the end of the first. The list must be sorted by file and start
    index. It is modified in place.

    Args:
        sources: Sources as dictionaries with file_path,
            first_character_index and last_character_index.

    Returns:
        The merged sources.
    """
    n = len(sources)
    i = 0
    while i < n - 1:
        first = sources[i]["last_character_index"]
        last = sources[i + 1]["first_character_index"]
        same_file = sources[i]["file_path"] == sources[i + 1]["file_path"]
        if first <= last and first + 30 >= last and same_file:
            sources[i]["last_character_index"] = (
                sources[i + 1]["last_character_index"])
            sources.pop(i + 1)
            n -= 1
            continue
        i += 1
    return sources
