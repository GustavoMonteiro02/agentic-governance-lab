from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from .env or environment variables."""

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "gemini-embedding-001"
    embedding_dimensionality: int = 768
    llm_temperature: float = 0.4
    llm_max_output_tokens: int = 2048

    # Qdrant vector database settings
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: Optional[str] = None
    qdrant_collection_name: str = "ai_law_documents"
    qdrant_timeout_seconds: int = 20

    # Hybrid reranking settings
    rag_candidate_k: int = 20
    rag_enable_llm_reranker: bool = True
    rag_reranker_max_candidates: int = 12
    rag_vector_weight: float = 0.55
    rag_metadata_weight: float = 0.20
    rag_reranker_weight: float = 0.25
    rag_keyword_max_scan: int = 2000
    rag_rrf_k: int = 60

    # Upload / document ingestion settings
    upload_dir: str = "data/uploads"
    uploaded_sources_catalog: str = "data/uploaded_sources.json"

    # Optional SQL persistence. Use PostgreSQL in production-like deployments,
    # e.g. postgresql+psycopg://user:password@localhost:5432/ai_governance
    database_url: str = "sqlite:///data/app.db"

    # Local auth/secrets. auth.py still reads env directly for headers,
    # these fields make diagnostics and redaction visible in /security/config.
    auth_enabled: bool = False
    app_api_key: str = "change_me_for_local_demo"
    auth_default_role: str = "admin"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
