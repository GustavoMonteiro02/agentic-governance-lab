import json
import math
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional


SearchResult = Dict[str, Any]


class SQLiteVectorStore:
    """Tiny vector store for the MVP.

    This is intentionally simple: embeddings are stored as JSON and similarity is
    calculated in Python. It is fine for small corpora. Later, migrate to Qdrant,
    Chroma, pgvector, or another vector DB.
    """

    def __init__(self, db_path: str = "data/rag.sqlite") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_id TEXT NOT NULL,
                title TEXT NOT NULL,
                url TEXT NOT NULL,
                category TEXT,
                jurisdiction TEXT,
                chunk_index INTEGER NOT NULL,
                text TEXT NOT NULL,
                embedding_json TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(source_id, chunk_index)
            )
            """
        )
        self.conn.commit()

    def clear(self) -> None:
        self.conn.execute("DELETE FROM chunks")
        self.conn.commit()

    def add_chunk(
        self,
        source_id: str,
        title: str,
        url: str,
        category: Optional[str],
        jurisdiction: Optional[str],
        chunk_index: int,
        text: str,
        embedding: List[float],
    ) -> None:
        self.conn.execute(
            """
            INSERT OR REPLACE INTO chunks (
                source_id, title, url, category, jurisdiction,
                chunk_index, text, embedding_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                source_id,
                title,
                url,
                category,
                jurisdiction,
                chunk_index,
                text,
                json.dumps(embedding),
            ),
        )
        self.conn.commit()

    def count_chunks(self) -> int:
        row = self.conn.execute("SELECT COUNT(*) AS count FROM chunks").fetchone()
        return int(row["count"])

    @staticmethod
    def _cosine_similarity(a: List[float], b: List[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(y * y for y in b))

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot / (norm_a * norm_b)

    def search(self, query_embedding: List[float], top_k: int = 5) -> List[SearchResult]:
        rows = self.conn.execute(
            """
            SELECT id, source_id, title, url, category, jurisdiction,
                   chunk_index, text, embedding_json
            FROM chunks
            """
        ).fetchall()

        scored: List[SearchResult] = []
        for row in rows:
            embedding = json.loads(row["embedding_json"])
            score = self._cosine_similarity(query_embedding, embedding)
            scored.append(
                {
                    "id": row["id"],
                    "source_id": row["source_id"],
                    "title": row["title"],
                    "url": row["url"],
                    "category": row["category"],
                    "jurisdiction": row["jurisdiction"],
                    "chunk_index": row["chunk_index"],
                    "text": row["text"],
                    "score": score,
                }
            )

        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[:top_k]
