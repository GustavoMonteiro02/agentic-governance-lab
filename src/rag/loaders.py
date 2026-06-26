import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader


Source = Dict[str, Any]


class SourceDownloadError(RuntimeError):
    """Raised when a source cannot be downloaded or validated."""


def load_sources(path: str = "data/sources.json") -> List[Source]:
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def _request_headers() -> Dict[str, str]:
    # Some official sites reject generic Python user agents.
    return {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0 Safari/537.36 AI-Governance-Workbench/1.0"
        ),
        "Accept": "text/html,application/pdf,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }


def _is_valid_content(content: bytes, source_type: str) -> bool:
    if not content or len(content) < 50:
        return False

    lowered = content[:300].lower()

    if source_type == "pdf":
        return content.startswith(b"%PDF")

    if source_type in {"html", "htm"}:
        return b"<html" in lowered or b"<!doctype html" in lowered or b"<body" in lowered

    if source_type in {"txt", "text", "md", "markdown"}:
        return True

    return True


def _download_url(url: str, source_type: str) -> bytes:
    response = requests.get(url, timeout=90, headers=_request_headers(), allow_redirects=True)
    response.raise_for_status()
    content = response.content

    if not _is_valid_content(content, source_type):
        content_type = response.headers.get("content-type", "unknown")
        raise SourceDownloadError(
            f"Downloaded content did not look like a valid {source_type}. "
            f"content-type={content_type}, bytes={len(content)}"
        )

    return content


def download_source(source: Source, raw_dir: str = "data/raw") -> Path:
    raw_path = Path(raw_dir)
    raw_path.mkdir(parents=True, exist_ok=True)

    output_path = raw_path / source["filename"]
    source_type = source.get("type", "pdf").lower()

    if output_path.exists():
        existing = output_path.read_bytes()
        if _is_valid_content(existing, source_type):
            return output_path
        # Avoid pypdf EmptyFileError or HTML-as-PDF errors from stale failed downloads.
        output_path.unlink(missing_ok=True)

    errors: List[str] = []
    candidate_urls = [source["url"]] + source.get("fallback_urls", [])

    for url in candidate_urls:
        try:
            content = _download_url(url, source_type)
            output_path.write_bytes(content)
            return output_path
        except Exception as exc:
            errors.append(f"{url} -> {exc}")

    raise SourceDownloadError(
        f"Could not download source '{source.get('title', source.get('id'))}'.\n"
        + "\n".join(errors)
    )


def extract_pdf_text(path: Path) -> str:
    if not path.exists() or path.stat().st_size == 0:
        raise SourceDownloadError(f"Cannot extract PDF text from empty/missing file: {path}")

    reader = PdfReader(str(path))
    pages: List[str] = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            pages.append(f"\n\n[Page {page_number}]\n{text}")

    return "\n".join(pages)


def extract_html_text(path: Path) -> str:
    html = path.read_text(encoding="utf-8", errors="ignore")
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
        tag.decompose()

    return soup.get_text(separator="\n")


def extract_plain_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def extract_text(source: Source, path: Path) -> str:
    source_type = source.get("type", "pdf").lower()

    if source_type == "pdf":
        return extract_pdf_text(path)

    if source_type in {"html", "htm"}:
        return extract_html_text(path)

    if source_type in {"txt", "text", "md", "markdown"}:
        return extract_plain_text(path)

    raise ValueError(f"Unsupported source type: {source_type}")
