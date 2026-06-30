# 08 — Mapa do código, dependências e endpoints

## Estrutura principal do projeto

```text
.
├── src/
│   ├── api.py
│   ├── schemas.py
│   ├── config.py
│   ├── chat_store.py
│   ├── guardrails.py
│   ├── providers/
│   │   └── gemini_provider.py
│   ├── rag/
│   │   ├── loaders.py
│   │   ├── chunking.py
│   │   ├── vector_store.py
│   │   ├── hybrid_reranker.py
│   │   └── pipeline.py
│   ├── agent/
│   │   ├── orchestrator.py
│   │   ├── tools.py
│   │   ├── structured_outputs.py
│   │   └── prompts.py
│   ├── observability/
│   │   └── tracing.py
│   ├── evaluation/
│   │   └── runner.py
│   └── documents/
│       └── upload_ingestion.py
├── web/
│   ├── index.html
│   └── static/
│       ├── app.js
│       └── styles.css
├── scripts/
│   ├── download_sources.py
│   ├── ingest_rag.py
│   ├── query_rag.py
│   ├── check_qdrant.py
│   └── run_evals.py
├── data/
│   ├── sources.json
│   ├── raw/
│   ├── uploads/
│   ├── chats/
│   ├── traces/
│   └── eval_results/
├── evals/
│   └── questions.json
├── mcp_server/
│   └── ai_law_mcp_server.py
├── docker-compose.yml
├── requirements.txt
└── requirements-mcp.txt
```

## Mapa visual de dependências

![Módulos Python](images/module_dependencies.png)

## Responsabilidade por ficheiro

| Ficheiro | Responsabilidade |
|---|---|
| `src/api.py` | Define API FastAPI, endpoints, ligação entre UI e lógica |
| `src/schemas.py` | Modelos Pydantic de requests/responses |
| `src/config.py` | Settings via `.env` |
| `src/providers/gemini_provider.py` | Wrapper para Gemini chat, JSON e embeddings |
| `src/rag/loaders.py` | Download e extração PDF/HTML/TXT |
| `src/rag/chunking.py` | Limpeza e divisão de texto em chunks |
| `src/rag/vector_store.py` | Qdrant search, filters, keyword search e upsert |
| `src/rag/hybrid_reranker.py` | Reranking por vector/metadata/LLM |
| `src/rag/pipeline.py` | Orquestra retrieval + answer generation |
| `src/agent/orchestrator.py` | LangGraph/sequential agent workflow |
| `src/agent/tools.py` | Tools internas do agente |
| `src/agent/structured_outputs.py` | Pydantic models para outputs do agente |
| `src/agent/prompts.py` | Prompts do agente |
| `src/guardrails.py` | Input/output guardrails + human review decision |
| `src/observability/tracing.py` | Cria/lista/transforma traces |
| `src/evaluation/runner.py` | Corre evals e exporta resultados |
| `src/documents/upload_ingestion.py` | Upload + extração + chunking + embedding + Qdrant |
| `src/chat_store.py` | Persistência local de conversas |
| `mcp_server/ai_law_mcp_server.py` | MCP tools server |

## Dependências principais

### `google-genai`

Usado para:

```text
chat generation
JSON generation
embeddings
```

Ficheiro:

```text
src/providers/gemini_provider.py
```

### `fastapi`

Usado para criar API backend.

Ficheiro:

```text
src/api.py
```

### `uvicorn`

Servidor ASGI para correr FastAPI.

Comando:

```bash
uvicorn src.api:app --reload
```

### `pydantic` e `pydantic-settings`

Usado para:

```text
schemas de request/response
structured outputs
settings .env
validação de tipos
```

### `qdrant-client`

Usado para comunicar com Qdrant.

Ficheiro:

```text
src/rag/vector_store.py
```

### `requests`

Usado para download de fontes públicas.

### `pypdf`

Usado para extrair texto de PDFs.

### `beautifulsoup4`

Usado para extrair texto de HTML.

### `python-multipart`

Necessário para upload de ficheiros com FastAPI.

### `langgraph`

Usado para agent orchestration.

O projeto tem fallback sequencial se LangGraph falhar.

### `mcp`

Dependência opcional para o MCP server.

Instalação separada:

```bash
pip install -r requirements-mcp.txt
```

## Configuração `.env`

Exemplo:

```env
GEMINI_API_KEY=your_key
GEMINI_MODEL=gemini-2.5-flash
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSIONALITY=768

QDRANT_URL=http://localhost:6333
QDRANT_COLLECTION_NAME=ai_law_documents

RAG_CANDIDATE_K=20
RAG_ENABLE_LLM_RERANKER=true
RAG_VECTOR_WEIGHT=0.55
RAG_METADATA_WEIGHT=0.20
RAG_RERANKER_WEIGHT=0.25
```

## Endpoints principais

| Endpoint | Método | Função |
|---|---:|---|
| `/` | GET | Serve UI |
| `/health` | GET | Health check |
| `/chat` | POST | Normal Gemini chat |
| `/rag/stats` | GET | Estado Qdrant/RAG |
| `/rag/metadata` | GET | Metadata options para UI |
| `/rag/chat` | POST | RAG Chat |
| `/agent/analyze` | POST | Agent Workbench |
| `/documents/upload` | POST | Upload e indexação |
| `/traces` | GET | Lista traces |
| `/traces/{run_id}` | GET | Raw trace |
| `/traces/{run_id}/view` | GET | Trace legível |
| `/evals/cases` | GET | Lista eval cases |
| `/evals/run` | POST | Corre evaluations |
| `/evals/results` | GET | Histórico evals |
| `/evals/results/{run_id}/export` | GET | Export JSON/CSV/MD |
| `/conversations` | GET/POST | Lista/cria conversas |
| `/reviews/decision` | POST | Guarda decisão humana |

## Scripts

### `scripts/download_sources.py`

Faz download dos documentos em `data/sources.json`.

### `scripts/ingest_rag.py`

Extrai texto, faz chunks, embeddings e upsert no Qdrant.

### `scripts/query_rag.py`

Testa o RAG pelo terminal.

### `scripts/check_qdrant.py`

Confirma conexão e estado da collection.

### `scripts/run_evals.py`

Corre evaluations pelo terminal.

## Relação entre API e módulos

Exemplo `/rag/chat`:

```text
src/api.py
  -> GuardrailEngine.check_input
  -> RagPipeline.answer
      -> GeminiProvider.embed_query
      -> QdrantVectorStore.search
      -> QdrantVectorStore.keyword_search
      -> HybridReranker.rerank
      -> GeminiProvider.chat
  -> GuardrailEngine.check_rag_answer
  -> TraceLogger
  -> RagChatResponse
```

Exemplo `/agent/analyze`:

```text
src/api.py
  -> GovernanceAgentOrchestrator.analyze
      -> input_guardrails_node
      -> classify_ai_system tool
      -> search_documents tool
          -> RagPipeline.retrieve
      -> structured_assessment_node
          -> GeminiProvider.chat_json
          -> AiSystemAssessment validation
      -> generate_checklist tool
      -> output_guardrails_node
      -> human_review_node
  -> AgentRunResponse
```

## O que acontece no arranque da API

Quando `src/api.py` é importado:

```python
provider = GeminiProvider()
rag_pipeline = RagPipeline()
guardrails = GuardrailEngine()
trace_logger = TraceLogger()
chat_store = ChatStore()
agent = GovernanceAgentOrchestrator(...)
```

Isto significa que estes objetos são criados uma vez no arranque da app.

## Possível melhoria futura

Em produção, em vez de singletons globais no `api.py`, poderias usar:

```text
FastAPI dependency injection
lifespan events
connection pooling
background workers
PostgreSQL
Redis queues
```

Mas para MVP/portfolio, a estrutura atual é simples e fácil de explicar.
