# AI Governance Agent Workbench — Guia profundo do projeto

Este diretório é a documentação técnica completa do projeto. A ideia é que consigas não só correr a aplicação, mas também explicar **o que acontece em cada interação**, **porque cada dependência existe**, **como os módulos comunicam** e **como defender o projeto numa entrevista para AI Engineer / Agentic Automation Engineer**.

## Como estudar esta documentação

Lê nesta ordem:

1. [`01_project_overview.md`](01_project_overview.md) — visão geral, problema, funcionalidades e valor de portfolio.
2. [`02_architecture.md`](02_architecture.md) — arquitetura geral, camadas e componentes.
3. [`03_runtime_flows.md`](03_runtime_flows.md) — o que acontece quando usas cada botão/modo da UI.
4. [`04_rag_deep_dive.md`](04_rag_deep_dive.md) — RAG, Qdrant, embeddings, metadados, hybrid retrieval e reranking.
5. [`05_agent_orchestrator.md`](05_agent_orchestrator.md) — LangGraph, state, tools, structured outputs e human review.
6. [`06_tools_mcp_guardrails_hitl.md`](06_tools_mcp_guardrails_hitl.md) — tools internas, MCP server, guardrails e human-in-the-loop.
7. [`07_observability_evaluation_chats.md`](07_observability_evaluation_chats.md) — traces, saved chats e evaluation dashboard.
8. [`08_code_map_dependencies.md`](08_code_map_dependencies.md) — mapa do código, dependências e endpoints.
9. [`09_interview_guide.md`](09_interview_guide.md) — explicação de 60 segundos, 5 minutos e perguntas prováveis.
10. [`10_future_roadmap.md`](10_future_roadmap.md) — melhorias futuras para tornar o projeto production-grade.

## Diagramas PNG incluídos

Os diagramas estão em `docs/images/`:

- `architecture.png` — arquitetura geral.
- `rag_pipeline.png` — pipeline completo de RAG.
- `agent_orchestrator.png` — workflow do agente.
- `data_persistence.png` — onde os dados ficam guardados.
- `module_dependencies.png` — dependências entre módulos Python.

Também deixei os `.dot` originais em `docs/diagrams/`, caso queiras editar e regenerar com Graphviz.

## Comandos principais do projeto

```bash
# 1. Ativar ambiente
source .venv/bin/activate

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Arrancar Qdrant
docker compose up -d qdrant

# 4. Fazer download das fontes oficiais
python -m scripts.download_sources

# 5. Indexar documentos no Qdrant
python -m scripts.ingest_rag

# 6. Correr aplicação
uvicorn src.api:app --reload
```

Abrir:

```text
http://127.0.0.1:8000
```

## Mental model do projeto

A forma mais simples de pensar neste projeto é:

```text
Web UI
  -> FastAPI backend
      -> Normal chat com Gemini
      -> RAG chat com Gemini + Qdrant
      -> Agent Workbench com LangGraph + tools + RAG + guardrails
      -> Upload de documentos com metadados
      -> Evaluations
      -> Traces
      -> Saved chats
```

A parte importante: isto já não é apenas um chatbot. É uma aplicação agentic com:

- LLM provider abstraction.
- RAG com vector database.
- Hybrid retrieval.
- Hybrid reranking.
- Metadata-aware filtering.
- LangGraph-style orchestration.
- Tool calling layer.
- Structured outputs com Pydantic.
- Guardrails.
- Human-in-the-loop.
- MCP server próprio.
- Tracing/observability.
- Evaluation dashboard.
- Persistent conversations.

## Frase para explicares o projeto rapidamente

> Criei um AI Governance Agent Workbench: uma plataforma agentic de RAG para analisar leis e frameworks de IA. Usa Gemini para geração e embeddings, Qdrant para vector search, hybrid retrieval e reranking para melhorar fontes, LangGraph para orquestrar um agente de análise de sistemas de IA, tools internas, guardrails, human-in-the-loop, traces, avaliações e upload de documentos com metadados.
