from typing import List


def clean_text(text: str) -> str:
    """Normalize whitespace while preserving readable legal/document text."""
    return " ".join(text.replace("\x00", " ").split())


def split_text(text: str, chunk_size: int = 1400, overlap: int = 250) -> List[str]:
    """Simple character-based chunker for the MVP.

    Later we can replace this with token-based chunking or semantic chunking.
    """
    cleaned = clean_text(text)
    if not cleaned:
        return []

    chunks: List[str] = []
    start = 0

    while start < len(cleaned):
        end = min(start + chunk_size, len(cleaned))
        chunk = cleaned[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(cleaned):
            break

        start = max(0, end - overlap)

    return chunks
