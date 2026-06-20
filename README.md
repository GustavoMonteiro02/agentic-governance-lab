# Gemini Agent MVP

This project starts as a simple Gemini chat MVP and now includes a lightweight RAG layer over AI governance and legal documents.

## What is included

- CLI chat with Gemini
- FastAPI `/chat` endpoint
- RAG CLI over indexed documents
- FastAPI `/rag/chat` endpoint
- Simple browser UI for testing normal chat and RAG
- Gemini embeddings
- Local SQLite vector store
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

## Run normal chat

```bash
python -m src.chat_cli
```

## Build the RAG index

First download the source documents:

```bash
python -m scripts.download_sources
```

Then ingest them into the local SQLite vector store:

```bash
python -m scripts.ingest_rag
```

This will:

1. Download PDFs into `data/raw/`
2. Extract text from PDFs
3. Split text into chunks
4. Create Gemini embeddings
5. Store chunks and embeddings in `data/rag.sqlite`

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

## Chat endpoint

POST `/chat`

```json
{
  "messages": [
    {"role": "system", "content": "You are helpful."},
    {"role": "user", "content": "Explain AI agents."}
  ]
}
```

## RAG endpoint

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
CLI or FastAPI
 ↓
RAG Pipeline
 ↓
SQLite Vector Store ← Gemini Embeddings ← Ingested documents
 ↓
Gemini chat model
 ↓
Answer with source labels
```

## Important notes

This is not legal advice. It is a technical RAG prototype over public AI governance documents.

The SQLite vector store is intentionally simple. It is good for an MVP, but later we can replace it with:

- Qdrant
- Chroma
- PostgreSQL + pgvector
- Pinecone

## Next recommended steps

1. Add source filtering by document/category.
2. Add citations with page numbers.
3. Add evaluation questions and expected answers.
4. Replace SQLite vector search with Qdrant or pgvector.
5. Add LangGraph orchestration.
6. Add MCP tools.
7. Replace the simple HTML UI with React/Next.js when the backend stabilizes.
