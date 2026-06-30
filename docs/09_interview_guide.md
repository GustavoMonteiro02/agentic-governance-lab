# 09 — Guia para explicar o projeto em entrevistas

## Explicação em 60 segundos

> Built an AI Governance Agent Workbench to analyze AI law and governance documents. It uses Gemini for chat and embeddings, Qdrant as a vector database, metadata-aware RAG, hybrid dense plus lexical retrieval, and hybrid reranking. On top of that I added an agent workflow with LangGraph-style orchestration, typed tools, structured Pydantic outputs, guardrails, human-in-the-loop decisions, persistent chats, traces, evaluation runs and a custom MCP server. The goal was to move beyond a simple chatbot and show how an enterprise-style agentic RAG system can be built, debugged, evaluated and explained.

## Explicação em português

> Criei uma plataforma chamada AI Governance Agent Workbench. O objetivo é analisar leis, frameworks e princípios de governação de IA, como AI Act, GDPR, NIST AI RMF e OECD. O projeto usa Gemini para geração e embeddings, Qdrant para pesquisa vetorial, metadados para filtros, hybrid search com dense + keyword, reranking híbrido, LangGraph para orquestração do agente, tools internas, outputs estruturados com Pydantic, guardrails, human-in-the-loop, traces, avaliações exportáveis, upload de documentos e um MCP server próprio.

## Explicação em 5 minutos

Estrutura:

```text
1. Problema
2. Arquitetura
3. RAG
4. Agente
5. Segurança/qualidade
6. Observabilidade/evals
7. Próximos passos
```

### 1. Problema

Empresas precisam avaliar sistemas de IA contra leis e frameworks, mas respostas de LLMs sem fontes podem hallucinar. Eu quis criar uma aplicação onde cada resposta tivesse contexto, fontes, scores, trace e controles.

### 2. Arquitetura

A UI chama uma API FastAPI. O backend tem três modos principais: normal chat, RAG chat e Agent Workbench. Gemini é usado para geração e embeddings. Qdrant guarda os chunks documentais. O agente usa tools internas e LangGraph-style state orchestration.

### 3. RAG

O pipeline faz download de fontes, extrai texto, limpa chunks, cria embeddings e guarda no Qdrant. Durante a pergunta, faz dense vector search, lexical keyword search, rank fusion e hybrid reranking. A resposta é gerada apenas com o contexto recuperado e cita `[S1]`, `[S2]`.

### 4. Agente

O Agent Workbench recebe uma descrição de um sistema de IA. Primeiro aplica guardrails, depois faz uma classificação rule-based, constrói uma query de retrieval mais rica, usa a tool `search_documents`, gera uma avaliação estruturada em JSON validado por Pydantic, cria uma checklist, aplica output guardrails e decide se precisa de revisão humana.

### 5. Segurança e qualidade

Adicionei guardrails para prompt injection, legal advice, falta de fontes e linguagem demasiado confiante. Também há human-in-the-loop quando o risco é alto, a confiança é baixa ou há warnings.

### 6. Observabilidade e evals

Cada run cria uma trace com eventos e timeline. A UI mostra traces de forma legível. Também criei um evaluation dashboard com casos RAG e agent, métricas de pass/fail, source hit, latency e export para JSON/CSV/Markdown.

### 7. Próximos passos

Para produção, adicionaria autenticação, PostgreSQL, RBAC, citations por artigo/parágrafo, queue workers, deployment cloud, CI/CD evals e integração real com RPA/Power Automate/UiPath.

## Perguntas prováveis e respostas

### Why did you use Qdrant?

> Qdrant is a dedicated vector database. It lets me store embeddings together with payload metadata and filter by fields like source_id, jurisdiction, category, topic or year. That is important for legal/governance RAG because sometimes semantic similarity is not enough; we need controlled retrieval.

### Why Gemini?

> I started with Gemini because it provides both text generation and embeddings, and it has a generous/free-friendly entry point for prototyping. I also isolated Gemini behind a provider class so the rest of the app is not tightly coupled to it.

### What is the difference between RAG Chat and Agent Workbench?

> RAG Chat answers a question using retrieved document chunks. Agent Workbench executes a multi-step workflow: input guardrails, system classification, document retrieval as a tool, structured assessment, checklist generation, output guardrails and human review decision.

### What makes this an agent?

> It has state, tools, an execution graph, structured intermediate results, guardrails and decisions. The LLM is not just answering directly; it is part of a controlled workflow that uses tools and persists execution traces.

### Why LangGraph?

> LangGraph is useful because agent workflows need explicit state and steps. Instead of letting the model decide everything inside one prompt, I can model the execution as nodes and edges, making it easier to debug, test and extend.

### Why hybrid retrieval?

> Dense vector search is good for semantic similarity, but legal documents often require exact terms. Keyword search catches exact terms like GDPR, Article, prohibited, high-risk or biometric. Combining dense and lexical retrieval gives better recall.

### What is reranking doing?

> The first retriever gets candidates. The reranker reorders them using vector similarity, metadata relevance and an optional LLM relevance score. This improves the final top sources sent to the LLM.

### How do guardrails work?

> I implemented input and output guardrails. Input guardrails detect prompt injection and legal advice requests. Output guardrails check if the answer has sources, citations and avoids overconfident legal language. The results feed into the human-review decision.

### What is human-in-the-loop here?

> The system decides when a human reviewer is needed. For example, low confidence, high/prohibited risk or guardrail warnings trigger a pending review status. A review decision can then be posted and saved in the audit trail.

### How do evaluations work?

> There is an eval runner with JSON test cases. RAG cases check expected sources, expected terms and source availability. Agent cases check structured output, expected risk level and source hits. Results are summarized and exportable.

### How do traces help?

> Traces record every run: inputs, tool calls, retrieval stats, guardrails, final assessment, duration and output. They make the system debuggable and auditable instead of a black box.

### Why Pydantic structured outputs?

> Pydantic validates that the model output has expected fields such as risk_level, confidence, obligations, missing_information and next_steps. This makes the output usable by the UI, evaluations and future automations.

### How would you improve this for production?

> I would add authentication, role-based access control, PostgreSQL for chats/traces/evals, cloud Qdrant, async workers for ingestion, document-level permissions, CI/CD evaluation gates, better article-level citations and integration with enterprise workflows like Jira, ServiceNow, UiPath or Power Automate.

## Explicação técnica curta de cada feature

| Feature | Como explicar |
|---|---|
| Gemini provider | Abstraction layer for chat, JSON and embeddings |
| Qdrant | Vector DB storing embeddings and metadata payloads |
| RAG | Retrieves source chunks before generation |
| Metadata filters | Restrict search by source, jurisdiction, category, topic, year |
| Hybrid search | Combines semantic and lexical retrieval |
| Reranking | Reorders candidate chunks before generation |
| LangGraph | Explicit stateful agent workflow |
| Tools | Typed Python actions called by the agent |
| MCP | Exposes tools to compatible external agent hosts |
| Guardrails | Safety and groundedness checks |
| HITL | Human review when confidence/risk/warnings require it |
| Traces | Audit trail and debugging timeline |
| Evals | Quality/regression tests for RAG and agent outputs |
| Saved chats | Persistent UX history with sources and trace IDs |

## Pergunta difícil: “Isto dá aconselhamento jurídico?”

Resposta:

> No. The system is designed as an informational governance assistant, not a legal-advice tool. It uses official sources to summarize likely obligations and missing information, includes disclaimers, and triggers human review for sensitive or low-confidence cases.

## Pergunta difícil: “Porque não usar apenas um prompt?”

Resposta:

> A single prompt is hard to debug, evaluate and control. This project separates retrieval, scoring, structured output validation, guardrails and tracing. That makes it much closer to a production-ready agentic system.

## Pergunta difícil: “Como sabes se o sistema funciona?”

Resposta:

> I added an evaluation system. It checks source hits, expected terms, structured output validity, expected risk levels and latency. The UI can run evaluations and export results, so I can compare changes over time.
