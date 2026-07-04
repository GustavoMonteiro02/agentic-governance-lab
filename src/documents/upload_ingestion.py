import json
import re
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fastapi import UploadFile

from src.config import settings
from src.providers.gemini_provider import GeminiProvider
from src.rag.chunking import split_text
from src.rag.loaders import extract_pdf_text, extract_html_text
from src.rag.vector_store import QdrantVectorStore
from src.citations.enricher import extract_legal_reference


PAGE_PATTERN = re.compile(r"\[Page\s+(\d+)\]")


def slugify(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip().lower()).strip("_")
    return value or str(uuid.uuid4())[:8]


def infer_page_range(chunk: str) -> Tuple[Optional[int], Optional[int]]:
    pages = [int(match) for match in PAGE_PATTERN.findall(chunk)]
    if not pages:
        return None, None
    return min(pages), max(pages)


def load_uploaded_sources() -> List[Dict[str, Any]]:
    path = Path(settings.uploaded_sources_catalog)
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def save_uploaded_source_metadata(source: Dict[str, Any]) -> None:
    path = Path(settings.uploaded_sources_catalog)
    path.parent.mkdir(parents=True, exist_ok=True)
    sources = load_uploaded_sources()
    sources = [item for item in sources if item.get("id") != source.get("id")]
    sources.append(source)
    path.write_text(json.dumps(sources, ensure_ascii=False, indent=2), encoding="utf-8")


async def ingest_uploaded_document(
    file: UploadFile,
    title: str,
    category: str,
    document_type: str,
    source_type: str,
    jurisdiction: str,
    jurisdiction_code: str,
    region: str,
    publisher: str,
    year: int,
    language: str,
    legal_status: str,
    topics: List[str],
    official: bool = False,
) -> Dict[str, Any]:
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    original_name = file.filename or "uploaded_document.pdf"
    suffix = Path(original_name).suffix.lower() or ".pdf"
    source_id = f"upload_{slugify(title)}_{str(uuid.uuid4())[:8]}"
    stored_filename = f"{source_id}{suffix}"
    path = upload_dir / stored_filename
    path.write_bytes(await file.read())

    if suffix == ".pdf":
        text = extract_pdf_text(path)
        loader_type = "pdf"
    elif suffix in {".html", ".htm"}:
        text = extract_html_text(path)
        loader_type = "html"
    elif suffix in {".txt", ".md"}:
        text = path.read_text(encoding="utf-8", errors="ignore")
        loader_type = "text"
    else:
        raise ValueError("Unsupported file type. Use PDF, HTML, TXT or Markdown.")

    chunks = split_text(text)
    if not chunks:
        raise ValueError("No text could be extracted from uploaded document.")

    provider = GeminiProvider()
    store = QdrantVectorStore()
    metadata = {
        "category": category,
        "document_type": document_type,
        "source_type": source_type,
        "jurisdiction": jurisdiction,
        "jurisdiction_code": jurisdiction_code,
        "region": region,
        "publisher": publisher,
        "year": int(year),
        "language": language,
        "official": bool(official),
        "legal_status": legal_status,
        "topics": topics,
        "uploaded": True,
        "filename": stored_filename,
        "loader_type": loader_type,
    }

    for chunk_index, chunk in enumerate(chunks):
        embedding = provider.embed_document(chunk, title=title)
        page_start, page_end = infer_page_range(chunk)
        chunk_metadata = dict(metadata)
        chunk_metadata["page_start"] = page_start
        chunk_metadata["page_end"] = page_end
        chunk_metadata.update({key: value for key, value in extract_legal_reference(chunk).items() if value})
        store.add_chunk(
            source_id=source_id,
            title=title,
            url=f"local://{stored_filename}",
            category=category,
            jurisdiction=jurisdiction,
            chunk_index=chunk_index,
            text=chunk,
            embedding=embedding,
            metadata=chunk_metadata,
        )

    source_record = {
        "id": source_id,
        "title": title,
        "url": f"local://{stored_filename}",
        "filename": stored_filename,
        "type": loader_type,
        **metadata,
    }
    save_uploaded_source_metadata(source_record)

    return {
        "source_id": source_id,
        "title": title,
        "chunks_indexed": len(chunks),
        "metadata": metadata,
    }


def ingest_local_document(
    file_path: Path,
    filename: str,
    title: str,
    category: str,
    document_type: str,
    source_type: str,
    jurisdiction: str,
    jurisdiction_code: str,
    region: str,
    publisher: str,
    year: int,
    language: str,
    legal_status: str,
    topics: List[str],
    official: bool = False,
    progress_callback=None,
) -> Dict[str, Any]:
    """Synchronous local-file ingestion used by background ingestion jobs.

    The existing async UploadFile ingestion is kept for backwards compatibility.
    This function lets the API create a job first, save the upload to disk, then run
    extraction/chunking/embedding/indexing in a background task with progress events.
    """
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    suffix = Path(filename).suffix.lower() or ".txt"
    source_id = f"upload_{slugify(title)}_{str(uuid.uuid4())[:8]}"
    stored_filename = f"{source_id}{suffix}"
    stored_path = upload_dir / stored_filename
    if file_path.resolve() != stored_path.resolve():
        stored_path.write_bytes(file_path.read_bytes())

    if progress_callback:
        progress_callback("Extract text", 20, suffix)
    if suffix == ".pdf":
        text = extract_pdf_text(stored_path)
        loader_type = "pdf"
    elif suffix in {".html", ".htm"}:
        text = extract_html_text(stored_path)
        loader_type = "html"
    elif suffix in {".txt", ".md"}:
        text = stored_path.read_text(encoding="utf-8", errors="ignore")
        loader_type = "text"
    else:
        raise ValueError("Unsupported file type. Use PDF, HTML, TXT or Markdown.")

    if progress_callback:
        progress_callback("Chunk document", 35, "sentence-aware chunking")
    chunks = split_text(text)
    if not chunks:
        raise ValueError("No text could be extracted from uploaded document.")

    provider = GeminiProvider()
    store = QdrantVectorStore()
    metadata = {
        "category": category,
        "document_type": document_type,
        "source_type": source_type,
        "jurisdiction": jurisdiction,
        "jurisdiction_code": jurisdiction_code,
        "region": region,
        "publisher": publisher,
        "year": int(year),
        "language": language,
        "official": bool(official),
        "legal_status": legal_status,
        "topics": topics,
        "uploaded": True,
        "filename": stored_filename,
        "loader_type": loader_type,
        "ingestion_mode": "background_job",
    }

    total = len(chunks)
    for chunk_index, chunk in enumerate(chunks):
        if progress_callback:
            progress = 40 + int(((chunk_index + 1) / max(1, total)) * 50)
            progress_callback("Embed and index chunks", progress, f"{chunk_index + 1}/{total}")
        embedding = provider.embed_document(chunk, title=title)
        page_start, page_end = infer_page_range(chunk)
        chunk_metadata = dict(metadata)
        chunk_metadata["page_start"] = page_start
        chunk_metadata["page_end"] = page_end
        chunk_metadata.update({key: value for key, value in extract_legal_reference(chunk).items() if value})
        store.add_chunk(
            source_id=source_id,
            title=title,
            url=f"local://{stored_filename}",
            category=category,
            jurisdiction=jurisdiction,
            chunk_index=chunk_index,
            text=chunk,
            embedding=embedding,
            metadata=chunk_metadata,
        )

    source_record = {
        "id": source_id,
        "title": title,
        "url": f"local://{stored_filename}",
        "filename": stored_filename,
        "type": loader_type,
        **metadata,
    }
    save_uploaded_source_metadata(source_record)
    if progress_callback:
        progress_callback("Completed", 100, f"{total} chunks indexed")

    return {"source_id": source_id, "title": title, "chunks_indexed": total, "metadata": metadata}
