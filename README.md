# Gemini Agent MVP — Chat + RAG + Qdrant

This project started as a simple Gemini chat MVP and now includes a RAG layer over public AI governance and legal documents using **Qdrant** as the vector database.

## What is included

- CLI chat with Gemini
- FastAPI `/chat` endpoint
- Simple browser UI for testing normal chat and RAG
- RAG CLI over indexed documents
- FastAPI `/rag/chat` endpoint
- FastAPI `/rag/stats` endpoint
- Gemini embeddings
- Qdrant vector database
- Docker Compose for local Qdrant
- Public source list in `data/sources.json`

## Current RAG sources

The starter corpus includes public documents about AI regulation and governance:

- EU AI Act — Regulation (EU) 2024/1689
- GDPR — Regulation (EU) 2016/679
- NIST AI Risk Management Framework 1.0
- NIST AI 600-1 Generative AI Profile
- OECD Recommendation on Artificial Intelligence, 2024 update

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

First download the source documents:

```bash
python -m scripts.download_sources
```

Then ingest them into Qdrant:

```bash
python -m scripts.ingest_rag
```

This will:

1. Download PDFs into `data/raw/`
2. Extract text from PDFs
3. Split text into chunks
4. Create Gemini embeddings
5. Store vectors and metadata in the Qdrant collection defined by `QDRANT_COLLECTION_NAME`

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

- **RAG Chat**: asks questions over the indexed documents and displays retrieved sources.
- **Normal Chat**: talks directly with Gemini without retrieval.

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

### RAG endpoint

POST `/rag/chat`

```json
{
  "question": "What practices are prohibited under the EU AI Act?",
  "top_k": 5
}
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
Qdrant vector search
 ↓
Relevant chunks
 ↓
Gemini chat model
 ↓
Answer with source labels
```

## Why Qdrant?

The previous MVP used SQLite and calculated cosine similarity in Python. That is fine for a tiny prototype, but Qdrant is closer to how RAG is implemented in real systems:

- stores vectors and payload metadata together;
- performs similarity search efficiently;
- supports collections;
- supports filtering by payload later;
- can run locally with Docker or remotely in Qdrant Cloud.

## Important notes

This is not legal advice. It is a technical RAG prototype over public AI governance documents.

## Next recommended steps

1. Add source filtering by document/category/jurisdiction using Qdrant payload filters.
2. Add citations with page numbers.
3. Add evaluation questions and expected answers.
4. Add document upload through the UI.
5. Add LangGraph orchestration.
6. Add MCP tools.
7. Add authentication if this becomes a real app.
