# Gemini Agent MVP — Chat + Hybrid-Reranked RAG + Qdrant

This project started as a simple Gemini chat MVP and now includes a RAG layer over public AI governance and legal documents using **Qdrant** as the vector database.

The current version adds **hybrid reranking** on top of metadata-filtered Qdrant retrieval.

## What is included

- CLI chat with Gemini
- FastAPI `/chat` endpoint
- Simple browser UI for normal chat and RAG
- RAG CLI over indexed documents
- FastAPI `/rag/chat` endpoint
- FastAPI `/rag/stats` endpoint
- FastAPI `/rag/metadata` endpoint
- Gemini embeddings
- Qdrant vector database
- Qdrant payload indexes for filter fields
- Docker Compose for local Qdrant
- Public source list in `data/sources.json`
- Metadata on every indexed chunk
- **Hybrid reranking** using:
  - Qdrant vector similarity
  - deterministic metadata scoring
  - optional Gemini LLM reranker scoring

## Current RAG sources

The starter corpus includes public documents about AI regulation and governance:

- EU AI Act — Regulation (EU) 2024/1689
- GDPR — Regulation (EU) 2016/679
- NIST AI Risk Management Framework 1.0
- NIST AI 600-1 Generative AI Profile
- OECD Recommendation on Artificial Intelligence, 2024 update

## Metadata model

Each source in `data/sources.json` includes metadata such as:

```json
{
  "id": "eu_ai_act_2024",
  "title": "EU AI Act - Regulation (EU) 2024/1689",
  "category": "law",
  "document_type": "regulation",
  "source_type": "official_law",
  "jurisdiction": "European Union",
  "jurisdiction_code": "EU",
  "region": "Europe",
  "publisher": "EUR-Lex / Official Journal of the European Union",
  "year": 2024,
  "language": "en",
  "official": true,
  "legal_status": "binding",
  "topics": ["ai_act", "prohibited_practices", "high_risk_ai"]
}
```

During ingestion, every chunk also receives:

```text
chunk_index
page_start
page_end
text
url
source metadata
```

This gives you both:

```text
semantic search by meaning
+ deterministic filtering by metadata
+ hybrid reranking for better final source selection
```

## How hybrid reranking works

The RAG pipeline now uses two stages:

```text
User question
 ↓
Gemini query embedding
 ↓
Qdrant vector search retrieves candidate_k chunks, for example 20
 ↓
Hybrid reranker scores each candidate
 ↓
Top_k final chunks are selected, for example 5
 ↓
Gemini answers using only those selected chunks
```

The hybrid score combines three signals:

```text
hybrid_score = vector_weight * vector_score
             + metadata_weight * metadata_score
             + reranker_weight * reranker_score
```

Default weights:

```env
RAG_VECTOR_WEIGHT=0.55
RAG_METADATA_WEIGHT=0.20
RAG_RERANKER_WEIGHT=0.25
```

### Score meanings

- `vector_score`: normalized semantic similarity from Qdrant.
- `metadata_score`: deterministic score based on query overlap with title, topics, jurisdiction, category, legal status, source type, etc.
- `reranker_score`: optional Gemini LLM score from 0.0 to 1.0 for how directly the chunk answers the question.
- `hybrid_score`: final score used to sort the sources.

This is useful because vector search is fast but can retrieve chunks that are only semantically similar. The reranker improves precision before the answer generation step.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and add your Gemini API key:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

The default Qdrant settings are:

```env
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=
QDRANT_COLLECTION_NAME=ai_law_documents
QDRANT_TIMEOUT_SECONDS=20
```

For local Docker Qdrant, leave `QDRANT_API_KEY` empty.

Hybrid reranking settings:

```env
RAG_CANDIDATE_K=20
RAG_ENABLE_LLM_RERANKER=true
RAG_RERANKER_MAX_CANDIDATES=12
RAG_VECTOR_WEIGHT=0.55
RAG_METADATA_WEIGHT=0.20
RAG_RERANKER_WEIGHT=0.25
```

## Start Qdrant locally

You need Docker installed.

```bash
docker compose up -d qdrant
```

Qdrant will be available at:

```text
http://localhost:6333
```

You can quickly check the connection:

```bash
python -m scripts.check_qdrant
```

## Run normal Gemini chat

```bash
python -m src.chat_cli
```

## Build the RAG index in Qdrant

If you already indexed the previous metadata version, you do **not necessarily** need to re-index for reranking, because reranking uses the existing payload fields.

If you want a clean rebuild:

```bash
python -m scripts.download_sources
python -m scripts.ingest_rag
```

This will:

1. Download PDFs into `data/raw/`
2. Extract text from PDFs
3. Split text into chunks
4. Infer page ranges where possible
5. Create Gemini embeddings
6. Store vectors + metadata payloads in Qdrant
7. Create payload indexes for common filter fields

## Query the RAG from terminal

```bash
python -m scripts.query_rag
```

Example questions:

```text
What practices are prohibited under the EU AI Act?
What does the AI Act say about high-risk AI systems?
How is personal data relevant to AI systems under GDPR?
What are the main NIST AI RMF functions?
What risks does the NIST Generative AI Profile mention?
```

The CLI prints the final answer, retrieval strategy, and per-source scores.

## Run API server and UI

```bash
uvicorn src.api:app --reload
```

Open the testing UI:

```text
http://127.0.0.1:8000
```

Open the API docs:

```text
http://127.0.0.1:8000/docs
```

The UI has two modes:

- **RAG Chat**: asks questions over indexed documents and displays retrieved sources.
- **Normal Chat**: talks directly with Gemini without retrieval.

The RAG UI includes controls for:

```text
Final sources
Qdrant candidates
LLM reranker on/off
Document
Category
Jurisdiction
Source type
Topic
Year from
Year to
Vector weight
Metadata weight
Reranker weight
```

Each returned source displays:

```text
Hybrid score
Vector score
Metadata score
Reranker score
Matched metadata terms
Preview
```

## API endpoints

### Health

GET `/health`

### RAG stats

GET `/rag/stats`

Example response:

```json
{
  "vector_store": "qdrant",
  "collection": "ai_law_documents",
  "chunks": 120
}
```

### RAG metadata catalog

GET `/rag/metadata`

Returns source catalog and available filter values for the UI.

### Chat endpoint

POST `/chat`

```json
{
  "messages": [
    {"role": "system", "content": "You are helpful."},
    {"role": "user", "content": "Explain AI agents."}
  ]
}
```

### RAG endpoint with hybrid reranking

POST `/rag/chat`

```json
{
  "question": "What practices are prohibited under the EU AI Act?",
  "top_k": 5,
  "candidate_k": 20,
  "use_reranker": true,
  "vector_weight": 0.55,
  "metadata_weight": 0.2,
  "reranker_weight": 0.25
}
```

### RAG endpoint with metadata filters and hybrid reranking

POST `/rag/chat`

```json
{
  "question": "What does the document say about high-risk AI systems?",
  "top_k": 5,
  "candidate_k": 20,
  "use_reranker": true,
  "vector_weight": 0.55,
  "metadata_weight": 0.2,
  "reranker_weight": 0.25,
  "filters": {
    "source_id": "eu_ai_act_2024",
    "category": "law",
    "jurisdiction_code": "EU",
    "topic": "high_risk_ai",
    "year_from": 2024,
    "year_to": 2024
  }
}
```

Example response shape:

```json
{
  "answer": "...",
  "sources": [
    {
      "label": "S1",
      "title": "EU AI Act - Regulation (EU) 2024/1689",
      "hybrid_score": 0.8761,
      "vector_score": 0.7523,
      "metadata_score": 0.3500,
      "reranker_score": 0.9200,
      "metadata_matched_terms": ["act", "high", "risk"]
    }
  ],
  "applied_filters": {},
  "retrieval_strategy": {
    "type": "hybrid_reranking",
    "first_stage": "qdrant_vector_search",
    "second_stage": "weighted_hybrid_reranking",
    "use_llm_reranker": true,
    "candidate_count": 20,
    "llm_reranked_count": 12,
    "weights": {
      "vector": 0.55,
      "metadata": 0.2,
      "reranker": 0.25
    },
    "llm_reranker_status": "ok"
  }
}
```

## Project structure

```text
gemini-agent-mvp/
  README.md
  requirements.txt
  docker-compose.yml
  .env.example
  data/
    sources.json
  scripts/
    check_qdrant.py
    download_sources.py
    ingest_rag.py
    query_rag.py
  src/
    api.py
    chat_cli.py
    config.py
    schemas.py
    providers/
      gemini_provider.py
    rag/
      chunking.py
      hybrid_reranker.py
      loaders.py
      pipeline.py
      vector_store.py
  web/
    index.html
    static/
      app.js
      styles.css
```

## Important note

This is a technical RAG prototype for AI governance and legal documents. It is **not legal advice**.

For the next step, you can add:

```text
upload PDFs from UI
manual metadata form before indexing
page-level citations
RAG evaluation dataset
Qdrant hybrid dense + sparse search
```
