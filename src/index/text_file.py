"""Chunking of text and markdown files."""
from .Chunk import Chunk
from ..utils import split_evey_n_character

EMPTY_TEXT_LENGTH = 0


def chunk_large_text(max_chunk_size: int, file: str, index: int,
                     text: str, title: str) -> list[Chunk]:
    """Split an oversized text into fixed-size chunks.

    Args:
        max_chunk_size: Maximum number of characters per chunk.
        file: Path of the file.
        index: Offset of the text in the file.
        text: Text to split.

    Returns:
        The chunks, in order.
    """
    chunks = []
    subtexts = split_evey_n_character(max_chunk_size, text)
    n = len(subtexts)
    for i in range(n):
        content = subtexts[i]
        if len(content.strip()) < EMPTY_TEXT_LENGTH:
            continue
        first = max_chunk_size * i + index
        last = first + min(max_chunk_size, len(content))
        content = title + " " + content
        chunks.append(
            Chunk(
                file_path=file,
                content=content,
                first_char_index=first,
                last_char_index=last,
                normalized=None,
                is_code=False))
    return chunks


def merge_chunks(chunks: list[Chunk],
                 max_chunk_size: int) -> list[Chunk]:
    """Merge consecutive chunks while they fit in max_chunk_size.

    The chunks must come from the same file and be in order. Merged
    contents are joined with a newline.

    Args:
        chunks: Chunks to merge (modified in place).
        max_chunk_size: Maximum number of characters per merged chunk.

    Returns:
        The merged chunks, in order.
    """
    n = len(chunks)
    if n == 0:
        return []
    i = 0
    j = 1
    ans_chunks = []
    while j < n:
        size = chunks[j].last_char_index - chunks[i].first_char_index
        if size <= max_chunk_size:
            chunks[i].last_char_index = chunks[j].last_char_index
            chunks[i].content += "\n" + chunks[j].content
        else:
            ans_chunks.append(chunks[i])
            i = j
        j += 1
    ans_chunks.append(chunks[i])
    return ans_chunks


def chunk_text(
        max_chunk_size: int,
        file: str,
        text: str,
        split_chars: list[str],
        split_chars_i: int = 0,
        index: int = 0) -> list[Chunk]:
    """Recursively split a text on a list of separators.

    Pieces that fit in max_chunk_size become chunks. Larger pieces are
    split with the next separator, or by fixed size when none is left.

    Args:
        max_chunk_size: Maximum number of characters per chunk.
        file: Path of the file.
        text: Text to split.
        split_chars: Separators, from the coarsest to the finest.
        split_chars_i: Index of the separator currently used.
        index: Offset of text in the file.

    Returns:
        The chunks of the text.
    """
    chunks = []

    subtexts = text.split(split_chars[split_chars_i])
    n = len(subtexts)
    len_subtexts = [len(subtext) for subtext in subtexts]
    for i_sub in range(n):
        current_index = index + \
            sum(len_subtexts[:i_sub]) + len(split_chars[split_chars_i]) * i_sub
        current_para_len = len_subtexts[i_sub]
        if current_para_len > max_chunk_size and split_chars_i < len(
                split_chars) - 1:
            temp_chunks = chunk_text(max_chunk_size,
                                     file,
                                     subtexts[i_sub],
                                     split_chars,
                                     split_chars_i + 1,
                                     index=current_index)
            merged_chunks = merge_chunks(temp_chunks, max_chunk_size)
            chunks += merged_chunks
        elif current_para_len > max_chunk_size:
            title = ""
            if split_chars[split_chars_i] in ["\n# ", "\n## ", "\n### "]:
                title = subtexts[i_sub].split('\n')[0]
            chunks += chunk_large_text(max_chunk_size, file, current_index,
                                       subtexts[i_sub], title)
        elif len(subtexts[i_sub].strip()) > EMPTY_TEXT_LENGTH:
            chunks.append(
                Chunk(
                    file_path=file,
                    first_char_index=current_index,
                    last_char_index=current_index +
                    current_para_len,
                    content=subtexts[i_sub],
                    normalized=None,
                    is_code=False))

    return chunks
