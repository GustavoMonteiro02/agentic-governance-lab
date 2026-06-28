import re
from typing import List


_SENTENCE_BOUNDARY_RE = re.compile(r"(?<=[.!?;:])\s+")
_WHITESPACE_RE = re.compile(r"\s+")


def clean_text(text: str) -> str:
    """Normalize extracted document text without creating unreadable chunks.

    PDF extraction often produces artifacts such as hyphenated line breaks
    ("organiza-\ntional") or hard line breaks inside sentences. For RAG this
    is harmful because previews/context can start in the middle of a broken word.
    This cleaner keeps paragraphs readable and removes common extraction noise.
    """
    if not text:
        return ""

    normalized = text.replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
    # Join words split by PDF line breaks: "organiza-\ntional" -> "organizational".
    normalized = re.sub(r"(?<=[A-Za-z])-\s*\n\s*(?=[A-Za-z])", "", normalized)
    # Convert single newlines inside paragraphs into spaces, preserve paragraph breaks.
    normalized = re.sub(r"(?<!\n)\n(?!\n)", " ", normalized)
    normalized = re.sub(r"\n{2,}", "\n\n", normalized)
    normalized = _WHITESPACE_RE.sub(" ", normalized)
    return normalized.strip()


def _best_boundary(text: str, start: int, preferred_end: int, min_end: int) -> int:
    """Find a friendly chunk boundary between min_end and preferred_end."""
    window = text[min_end:preferred_end]
    if not window:
        return preferred_end

    # Prefer sentence/section boundaries near the end of the window.
    candidates = []
    for match in _SENTENCE_BOUNDARY_RE.finditer(window):
        candidates.append(min_end + match.end())
    if candidates:
        return candidates[-1]

    # Then paragraph/line markers or punctuation.
    for separator in ["\n\n", ". ", "; ", ": ", " — ", " - "]:
        idx = text.rfind(separator, min_end, preferred_end)
        if idx != -1:
            return idx + len(separator)

    # Finally, avoid cutting words.
    idx = text.rfind(" ", min_end, preferred_end)
    if idx != -1:
        return idx + 1

    return preferred_end


def _move_to_word_boundary(text: str, index: int) -> int:
    if index <= 0:
        return 0
    if index >= len(text):
        return len(text)
    while index < len(text) and not text[index].isspace() and text[index - 1].isalnum():
        index += 1
    while index < len(text) and text[index].isspace():
        index += 1
    return min(index, len(text))


def split_text(text: str, chunk_size: int = 1400, overlap: int = 220) -> List[str]:
    """Sentence/word-aware chunking for legal and governance documents.

    The old MVP chunker used fixed character windows. That produced chunks and
    UI previews starting with broken words like "nizational". This version:
    - cleans PDF extraction artifacts;
    - ends chunks on sentence/space boundaries when possible;
    - moves overlap starts to word boundaries;
    - keeps enough overlap for context continuity.
    """
    cleaned = clean_text(text)
    if not cleaned:
        return []

    chunks: List[str] = []
    start = 0
    text_length = len(cleaned)
    min_chunk_size = max(300, int(chunk_size * 0.55))

    while start < text_length:
        preferred_end = min(start + chunk_size, text_length)
        if preferred_end >= text_length:
            end = text_length
        else:
            min_end = min(start + min_chunk_size, preferred_end)
            end = _best_boundary(cleaned, start, preferred_end, min_end)
            if end <= start:
                end = preferred_end

        chunk = cleaned[start:end].strip(" \n\t-–—,:;")
        if chunk:
            chunks.append(chunk)

        if end >= text_length:
            break

        next_start = max(0, end - overlap)
        next_start = _move_to_word_boundary(cleaned, next_start)
        if next_start <= start:
            next_start = _move_to_word_boundary(cleaned, end)
        start = next_start

    return chunks
