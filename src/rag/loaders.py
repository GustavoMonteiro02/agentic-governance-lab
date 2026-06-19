import json
from pathlib import Path
from typing import Any, Dict, List

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader


Source = Dict[str, Any]


def load_sources(path: str = "data/sources.json") -> List[Source]:
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def download_source(source: Source, raw_dir: str = "data/raw") -> Path:
    raw_path = Path(raw_dir)
    raw_path.mkdir(parents=True, exist_ok=True)

    output_path = raw_path / source["filename"]
    if output_path.exists() and output_path.stat().st_size > 0:
        return output_path

    response = requests.get(
        source["url"],
        timeout=60,
        headers={"User-Agent": "gemini-agent-mvp/0.2 (+local-rag-project)"},
    )
    response.raise_for_status()

    output_path.write_bytes(response.content)
    return output_path


def extract_pdf_text(path: Path) -> str:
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

    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()

    return soup.get_text(separator="\n")


def extract_text(source: Source, path: Path) -> str:
    source_type = source.get("type", "pdf").lower()

    if source_type == "pdf":
        return extract_pdf_text(path)

    if source_type in {"html", "htm"}:
        return extract_html_text(path)

    raise ValueError(f"Unsupported source type: {source_type}")
