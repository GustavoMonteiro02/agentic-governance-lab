# 02 — Arquitetura geral

## Visão geral

A arquitetura divide-se em 7 camadas principais:

```text
1. User Interface
2. FastAPI Backend
3. LLM Provider Layer
4. RAG Layer
5. Agent Layer
6. Persistence / Observability Layer
7. External Tooling Layer
```

Diagrama geral:

![Arquitetura geral](images/architecture.png)

## 1. User Interface

Ficheiros principais:

```text
web/index.html
web/static/app.js
web/static/styles.css
```

A UI não contém inteligência de IA. Ela é responsável por:

- Mostrar os modos da app.
- Enviar requests para a API.
- Mostrar respostas.
- Mostrar sources.
- Mostrar scores.
- Mostrar traces.
- Guardar chats via backend.
- Lançar evaluations.
- Fazer upload de documentos.

A UI comunica com a API usando `fetch()` em JavaScript.

Exemplo conceptual:

```text
User escreve pergunta
  -> app.js chama POST /rag/chat
  -> FastAPI responde JSON
  -> app.js renderiza answer + sources + trace_id
```

## 2. FastAPI Backend

Ficheiro central:

```text
src/api.py
```

É o ponto de entrada da aplicação. Define endpoints como:

```text
GET  /
GET  /health
POST /chat
POST /rag/chat
POST /agent/analyze
POST /documents/upload
GET  /traces
GET  /traces/{run_id}/view
POST /evals/run
GET  /conversations
```

Responsabilidades do backend:

- Receber requests da UI.
- Validar inputs com Pydantic.
- Chamar Gemini, RAG pipeline ou Agent Orchestrator.
- Criar traces.
- Guardar chats.
- Devolver JSON estruturado para a UI.

## 3. LLM Provider Layer

Ficheiro:

```text
src/providers/gemini_provider.py
```

Responsabilidades:

- Isolar código específico do Gemini.
- Gerar respostas normais.
- Gerar JSON estruturado.
- Gerar embeddings para documentos e queries.

Isto é importante porque impede que o resto da app fique preso ao Gemini. Mais tarde podes criar:

```text
OpenAIProvider
AzureOpenAIProvider
GroqProvider
OllamaProvider
```

sem reescrever a arquitetura.

## 4. RAG Layer

Ficheiros principais:

```text
src/rag/loaders.py
src/rag/chunking.py
src/rag/vector_store.py
src/rag/hybrid_reranker.py
src/rag/pipeline.py
```

Responsabilidades:

- Fazer download/extrair texto dos documentos.
- Limpar texto e dividir em chunks.
- Criar embeddings com Gemini.
- Guardar chunks no Qdrant.
- Pesquisar semanticamente e lexicalmente.
- Reordenar candidatos.
- Construir contexto para o LLM.
- Gerar resposta com fontes.

## 5. Agent Layer

Ficheiros principais:

```text
src/agent/orchestrator.py
src/agent/tools.py
src/agent/structured_outputs.py
src/agent/prompts.py
```

Responsabilidades:

- Receber descrição de um sistema de IA.
- Manter state durante a execução.
- Chamar tools internas.
- Procurar evidência documental.
- Gerar avaliação estruturada.
- Criar checklist.
- Aplicar guardrails.
- Decidir se precisa de human review.

## 6. Persistence / Observability Layer

Ficheiros:

```text
src/chat_store.py
src/observability/tracing.py
src/evaluation/runner.py
```

Diretórios:

```text
data/chats/
data/traces/
data/eval_results/
data/uploads/
data/raw/
data/uploaded_sources.json
data/reviews.jsonl
```

Diagrama de persistência:

![Persistência de dados](images/data_persistence.png)

## 7. External Tooling Layer

Inclui:

```text
Qdrant via Docker
Gemini API
MCP server opcional
```

Ficheiros:

```text
docker-compose.yml
mcp_server/ai_law_mcp_server.py
requirements-mcp.txt
```

O Qdrant corre como serviço separado. A API comunica com ele via `qdrant-client`.

## Fluxo geral de dados

```text
User
  -> Browser/UI
  -> FastAPI endpoint
  -> Pydantic request model
  -> Provider/RAG/Agent
  -> Gemini/Qdrant/tools
  -> Pydantic response model
  -> Trace saved
  -> Chat saved
  -> UI renders answer
```

## Porque esta arquitetura é boa

Ela separa responsabilidades:

| Camada | Responsabilidade | Benefício |
|---|---|---|
| UI | Experiência visual | Fácil alterar sem mexer na IA |
| API | Orquestra requests | Centraliza validação e endpoints |
| Provider | LLM/embeddings | Trocar modelo fica fácil |
| RAG | Conhecimento documental | Respostas grounded |
| Agent | Decisão multi-step | Demonstra agentic workflows |
| Tools | Ações estruturadas | Testável e reutilizável |
| Traces | Observabilidade | Debugging e auditoria |
| Evals | Qualidade | Regressão e comparação |

## Mapa de módulos

![Dependências entre módulos](images/module_dependencies.png)

## Ideia-chave

O projeto tem uma separação muito importante:

```text
LLM ≠ Agent ≠ RAG ≠ Tool
```

- **LLM**: gera texto, JSON e embeddings.
- **RAG**: encontra contexto relevante.
- **Agent**: decide etapas e usa ferramentas.
- **Tool**: executa uma ação concreta.
- **Guardrail**: verifica segurança/qualidade.
- **Trace**: grava o que aconteceu.
