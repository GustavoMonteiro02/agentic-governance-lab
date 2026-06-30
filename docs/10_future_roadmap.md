# 10 — Roadmap futuro e melhorias production-grade

Este projeto já é forte para portfolio, mas há várias melhorias que o aproximariam de produção.

## 1. Autenticação e autorização

Adicionar:

```text
login
roles
permissions
```

Perfis possíveis:

| Role | Permissões |
|---|---|
| Viewer | Perguntar ao RAG e ver respostas |
| Analyst | Usar Agent Workbench e exportar reports |
| Reviewer | Aprovar/rejeitar human review |
| Admin | Upload/indexação/gestão de fontes |

## 2. PostgreSQL para persistência

Atualmente:

```text
data/chats/*.json
data/traces/*.json
data/eval_results/*.json
```

Futuro:

```text
PostgreSQL tables:
  conversations
  messages
  traces
  trace_events
  eval_runs
  eval_results
  review_decisions
  documents
  document_chunks
```

Benefícios:

- Pesquisa histórica.
- Escalabilidade.
- Multi-user.
- Dashboards.
- Segurança.

## 3. Background workers

Ingestão de PDFs grandes pode demorar.

Melhoria:

```text
FastAPI -> queue -> worker -> Qdrant
```

Ferramentas possíveis:

```text
Celery
Dramatiq
RQ
Redis Queue
```

## 4. Better citations

Hoje as fontes são chunks `[S1]`, `[S2]`.

Melhorias:

```text
page numbers reais
article numbers
paragraph references
quote spans
highlight no documento
```

Isto é especialmente importante para AI laws.

## 5. Advanced document parsing

Melhorar extração com:

```text
layout-aware parsing
tables extraction
OCR fallback
heading-aware chunking
article-aware chunking para leis
```

Para documentos legais, chunking por artigo/secção é melhor do que chunking por tamanho.

## 6. Real sparse vectors

Hoje keyword search é app-level BM25-like.

Melhoria:

```text
Qdrant sparse vectors
BM25/SPLADE embeddings
native hybrid queries
```

Isto daria hybrid retrieval ainda mais robusto.

## 7. Evaluation CI/CD

Hoje evaluations correm pela UI ou script.

Melhoria:

```text
GitHub Actions:
  run evals on pull request
  fail if pass rate drops
  export eval report artifact
```

Isto demonstra MLOps/LLMOps.

## 8. Cost and latency tracking

Adicionar:

```text
token usage
estimated cost per run
latency per step
model call count
embedding call count
```

## 9. Multi-provider support

Adicionar providers:

```text
OpenAIProvider
AzureOpenAIProvider
GroqProvider
OllamaProvider
```

Permitir selecionar na UI:

```text
Gemini
OpenAI
Azure OpenAI
Local Ollama
```

## 10. Report generation

Exportar agent assessments para:

```text
PDF
DOCX
Markdown
JSON
```

Reports possíveis:

```text
AI System Risk Assessment
AI Act Compliance Checklist
GDPR AI Processing Review
Governance Evidence Report
```

## 11. Real automation integrations

Como tens background em RPA, esta é uma melhoria muito forte.

Integrações possíveis:

```text
UiPath Orchestrator API
Power Automate webhook
Jira ticket creation
ServiceNow ticket creation
Email draft
Teams notification
```

Exemplo:

```text
Agent detects high-risk AI system
  -> creates review task
  -> attaches assessment report
  -> notifies compliance reviewer
```

## 12. Project memory

Adicionar entidades persistentes:

```text
AI systems
assessments
owners
review status
documents used
open risks
next actions
```

Assim a app deixa de ser apenas chat-based e vira um workspace completo.

## 13. Security hardening

Adicionar:

```text
rate limiting
file size limits
allowed MIME types
virus scanning
secret protection
prompt injection scanner for uploaded documents
safe HTML rendering
```

## 14. Better MCP integration

Melhorar MCP server:

```text
resources para documentos
prompts para workflows
more tools
OAuth/security
integration docs
```

Tools futuras:

```text
create_ai_system_record
run_governance_assessment
export_assessment_report
submit_human_review
list_pending_reviews
```

## 15. Roadmap recomendado para portfolio

### Próxima Sprint

```text
1. Criar report export Markdown/PDF
2. Melhorar eval cases
3. Corrigir IDs esperados nos evals
4. Adicionar screenshots ao README
```

### Sprint seguinte

```text
1. PostgreSQL para chats/traces/evals
2. Auth simples
3. Document permissions
4. Better article/page citations
```

### Sprint avançada

```text
1. UiPath/Power Automate integration
2. CI/CD eval gates
3. Multi-provider selection
4. Cloud deployment
```

## Como posicionar isto no CV/GitHub

Sugestão:

```text
AI Governance Agent Workbench — Agentic RAG platform for AI law and compliance analysis.
Built with FastAPI, Gemini, Qdrant, LangGraph, metadata-aware RAG, hybrid search, reranking, Pydantic structured outputs, guardrails, human-in-the-loop, MCP server, tracing and evaluation dashboard.
```

Bullet points:

```text
- Built a metadata-aware RAG system over AI governance/legal documents using Gemini embeddings and Qdrant.
- Implemented hybrid dense + lexical retrieval with reciprocal rank fusion and LLM-assisted reranking.
- Designed a LangGraph-style governance agent with typed tools, structured outputs and human-review decisions.
- Added guardrails for source grounding, legal-advice disclaimers and prompt-injection warnings.
- Built an observability layer with run traces, timeline views, persistent chats and evaluation exports.
```
