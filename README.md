# Gemini Agent MVP — Chat + Metadata-Filtered RAG + Qdrant

This project started as a simple Gemini chat MVP and now includes a RAG layer over public AI governance and legal documents using **Qdrant** as the vector database.

The current version adds **rich metadata** and **payload filters**, so retrieval can be restricted by document, category, jurisdiction, source type, topic, year, and other fields.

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
```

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

Because this version changed the payload schema, recreate the index:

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

The RAG UI now includes filters for:

```text
Document
Category
Jurisdiction
Source type
Topic
Year from
Year to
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

### RAG endpoint without filters

POST `/rag/chat`

```json
{
  "question": "What practices are prohibited under the EU AI Act?",
  "top_k": 5
}
```

### RAG endpoint with metadata filters

POST `/rag/chat`

```json
{
  "question": "What does the document say about high-risk AI systems?",
  "top_k": 5,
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

Supported filters:

```text
source_id
category
document_type
source_type
jurisdiction_code
region
publisher
language
legal_status
topic
year_from
year_to
```

## MVP architecture

```text
User
 ↓
CLI or FastAPI/UI
 ↓
RAG Pipeline
 ↓
Gemini embedding for query
 ↓
Qdrant vector search + payload filters
 ↓
Relevant chunks with metadata
 ↓
Gemini chat model
 ↓
Answer with source labels and metadata
```

## Why metadata matters

Embeddings are good at semantic similarity, but they do not reliably enforce business constraints.

For example, this question:

```text
What does EU law say about prohibited AI practices?
```

should probably search only:

```text
jurisdiction_code = EU
category = law
topic = prohibited_practices
```

That is why production RAG systems usually combine:

```text
vector similarity
+ metadata filtering
+ reranking/evaluation later
```

## Why Qdrant?

Qdrant stores vectors and payload metadata together, supports collections, and supports filtering by payload fields. That makes it much closer to a real RAG vector database than the previous SQLite-only MVP.

## Important notes

This is not legal advice. It is a technical RAG prototype over public AI governance documents.

## Next recommended steps

1. Add document upload through the UI.
2. Add page-level citations with clickable page references.
3. Add reranking after Qdrant retrieval.
4. Add evaluation questions and expected answers.
5. Add LangGraph orchestration.
6. Add MCP tools for external sources.
7. Add authentication if this becomes a real app.
