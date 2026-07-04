import re
from typing import Any, Dict, Optional

ARTICLE_RE = re.compile(r"\bArticle\s+(\d+[A-Za-z]?)\b", re.IGNORECASE)
ANNEX_RE = re.compile(r"\bAnnex\s+([IVXLC]+|\d+[A-Za-z]?)\b", re.IGNORECASE)
CHAPTER_RE = re.compile(r"\bChapter\s+([IVXLC]+|\d+)\b", re.IGNORECASE)
SECTION_RE = re.compile(r"\bSection\s+(\d+[A-Za-z]?)\b", re.IGNORECASE)
RECITAL_RE = re.compile(r"\bRecital\s+(\d+[A-Za-z]?)\b", re.IGNORECASE)
NIST_FUNCTION_RE = re.compile(r"\b(Govern|Map|Measure|Manage)\b", re.IGNORECASE)
GDPR_ARTICLE_RE = re.compile(r"\bArt\.\s*(\d+[A-Za-z]?)\b", re.IGNORECASE)
HEADING_RE = re.compile(r"(?:^|\n)\s*([A-Z][A-Za-z0-9 ,;:\-()]{8,110})\s*(?:\n|$)")


def _title(value: str) -> str:
    return " ".join(str(value).strip().split())


def detect_article(text: str) -> Optional[str]:
    text = text or ""
    match = ARTICLE_RE.search(text) or GDPR_ARTICLE_RE.search(text)
    return f"Article {match.group(1)}" if match else None


def detect_chapter(text: str) -> Optional[str]:
    match = CHAPTER_RE.search(text or "")
    return f"Chapter {match.group(1)}" if match else None


def detect_section(text: str) -> Optional[str]:
    text = text or ""
    for regex, label in [(ANNEX_RE, "Annex"), (SECTION_RE, "Section"), (RECITAL_RE, "Recital")]:
        match = regex.search(text)
        if match:
            return f"{label} {match.group(1)}"
    return None


def detect_governance_function(text: str) -> Optional[str]:
    match = NIST_FUNCTION_RE.search(text or "")
    if not match:
        return None
    return f"NIST AI RMF {match.group(1).title()} function"


def detect_section_heading(text: str) -> Optional[str]:
    text = text or ""
    # Legal references should win over generic heading extraction.
    for detector in (detect_section, detect_governance_function):
        value = detector(text)
        if value:
            return value
    heading = HEADING_RE.search(text)
    if heading:
        candidate = _title(heading.group(1))
        if len(candidate) <= 110:
            return candidate
    return None


def extract_legal_reference(text: str) -> Dict[str, Optional[str]]:
    text = text or ""
    return {
        "article": detect_article(text),
        "chapter": detect_chapter(text),
        "section_heading": detect_section_heading(text),
    }


def build_citation(source: Dict[str, Any]) -> str:
    title = source.get("title") or source.get("source_id") or "Unknown source"
    text = source.get("text") or source.get("preview") or ""
    refs = extract_legal_reference(text)
    article = source.get("article") or refs.get("article")
    chapter = source.get("chapter") or refs.get("chapter")
    heading = source.get("section_heading") or refs.get("section_heading")

    parts = [str(title)]
    for value in [chapter, article, heading]:
        if value and value not in parts:
            parts.append(str(value))
    ps = source.get("page_start")
    pe = source.get("page_end")
    if ps and pe:
        parts.append(f"pp. {ps}-{pe}" if ps != pe else f"p. {ps}")
    elif ps:
        parts.append(f"p. {ps}")
    if source.get("chunk_index") is not None:
        parts.append(f"chunk {source.get('chunk_index')}")
    return " · ".join(parts)


def enrich_source_citation(source: Dict[str, Any]) -> Dict[str, Any]:
    refs = extract_legal_reference(source.get("text") or source.get("preview") or "")
    for key, value in refs.items():
        source.setdefault(key, value)
    source["citation"] = build_citation(source)
    return source
