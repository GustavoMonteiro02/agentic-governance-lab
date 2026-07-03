import re
from typing import Any, Dict, Optional

ARTICLE_RE = re.compile(r"\bArticle\s+(\d+[A-Za-z]?)\b", re.IGNORECASE)
SECTION_RE = re.compile(r"\b(Chapter\s+[IVXLC]+|Section\s+\d+|Annex\s+[IVXLC]+|Recital\s+\d+)\b", re.IGNORECASE)
HEADING_RE = re.compile(r"(?:^|\n)\s*([A-Z][A-Za-z0-9 ,;:\-()]{8,90})\s*(?:\n|$)")


def detect_article(text: str) -> Optional[str]:
    match = ARTICLE_RE.search(text or "")
    return f"Article {match.group(1)}" if match else None


def detect_section_heading(text: str) -> Optional[str]:
    match = SECTION_RE.search(text or "")
    if match:
        return match.group(1).strip()
    heading = HEADING_RE.search(text or "")
    if heading:
        candidate = " ".join(heading.group(1).split())
        if len(candidate) <= 90:
            return candidate
    return None


def build_citation(source: Dict[str, Any]) -> str:
    title = source.get("title") or source.get("source_id") or "Unknown source"
    parts = [str(title)]
    article = source.get("article") or detect_article(source.get("text") or source.get("preview") or "")
    heading = source.get("section_heading") or detect_section_heading(source.get("text") or source.get("preview") or "")
    if article:
        parts.append(article)
    elif heading:
        parts.append(heading)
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
    text = source.get("text") or source.get("preview") or ""
    source.setdefault("article", detect_article(text))
    source.setdefault("section_heading", detect_section_heading(text))
    source["citation"] = build_citation(source)
    return source
