# 01 — Visão geral do projeto

## Nome do projeto

**AI Governance Agent Workbench**

Subtítulo sugerido para portfolio:

> An agentic RAG platform for AI law, governance, risk assessment and compliance automation.

## Problema que o projeto resolve

Empresas que querem implementar sistemas de IA precisam de responder a perguntas como:

- O sistema pode ser considerado high-risk?
- Que documentos legais ou frameworks são relevantes?
- Há obrigações de transparência, supervisão humana, gestão de risco ou privacidade?
- Que informação ainda falta para avaliar o sistema?
- A resposta está baseada em fontes ou é apenas uma opinião do modelo?
- Como auditar o que o agente fez?

Um chatbot simples não resolve bem isto, porque pode responder sem fontes, inventar obrigações ou esconder como chegou à resposta. Este projeto demonstra uma abordagem mais profissional: **RAG + agente + ferramentas + guardrails + tracing + avaliação**.

## Funcionalidades atuais

A aplicação tem várias áreas:

| Área | O que faz | Demonstra |
|---|---|---|
| Normal Chat | Conversa direta com Gemini | Provider abstraction, LLM integration |
| RAG Chat | Responde usando documentos indexados | RAG, Qdrant, embeddings, metadata filters |
| Agent Workbench | Analisa descrições de sistemas de IA | LangGraph, tools, structured outputs, human review |
| Upload Docs | Faz upload e indexação de documentos | Ingestion pipeline, metadata engineering |
| Traces | Mostra execução passo a passo | Observability, debugging, auditability |
| Evaluations | Corre testes e exporta resultados | LLM/RAG evaluation, QA, regression testing |
| Saved Chats | Guarda conversas | Persistence, UX, replayability |

## Evolução do MVP

O projeto evoluiu em camadas:

```text
MVP 1: Chat com Gemini
MVP 2: RAG com documentos de AI law
MVP 3: Qdrant vector database
MVP 4: Metadata filters
MVP 5: Hybrid reranking
MVP 6: UI simples
MVP 7: Agent Workbench
MVP 8: Guardrails + human-in-the-loop
MVP 9: Evaluations + export
MVP 10: Traces + saved chats
```

Isto é muito bom para portfolio porque mostra progressão real de produto, não apenas um script isolado.

## O que torna este projeto agentic

Um RAG normal faz:

```text
Pergunta -> retrieve chunks -> LLM responde
```

Este projeto, na parte Agent Workbench, faz:

```text
Descrição do sistema
  -> input guardrails
  -> classificação preliminar
  -> pesquisa documental orientada pelo contexto
  -> avaliação estruturada
  -> checklist
  -> output guardrails
  -> decisão de human review
  -> trace/audit log
```

Ou seja, há:

- **Estado**: `GovernanceAgentState` acompanha dados ao longo da execução.
- **Ferramentas**: `classify_ai_system`, `search_documents`, `generate_checklist`.
- **Orquestração**: LangGraph ou fallback sequencial.
- **Validação**: Pydantic structured outputs.
- **Controlo**: guardrails e human-in-the-loop.
- **Observabilidade**: traces persistidas.

## Fontes documentais iniciais

O projeto começa com documentos oficiais e estáveis:

| Fonte | Tipo | Metadados importantes |
|---|---|---|
| EU AI Act — Regulation (EU) 2024/1689 | Lei | `category=law`, `jurisdiction_code=EU`, `legal_status=binding` |
| GDPR — Regulation (EU) 2016/679 | Lei | `category=law`, `jurisdiction_code=EU`, `topics=privacy/personal_data` |
| NIST AI RMF 1.0 | Framework | `category=framework`, `jurisdiction_code=US`, `topics=risk_management` |
| NIST AI 600-1 GenAI Profile | Framework | `topics=generative_ai/synthetic_content` |
| OECD AI Principles | Princípios | `category=principles`, `jurisdiction_code=OECD` |

## Valor para entrevistas

Este projeto permite demonstrar várias competências importantes:

- Integração com LLMs via API.
- RAG com Qdrant.
- Document ingestion.
- Embeddings.
- Hybrid retrieval.
- Reranking.
- Agent orchestration.
- Tool calling.
- Structured outputs.
- Guardrails.
- Human-in-the-loop.
- Evaluation system.
- Observability/tracing.
- UI + backend + Docker.
- MCP server próprio.

## Limitações atuais

Este projeto é um MVP avançado, mas ainda não é produção. Limitações:

- Persistência local em JSON, não PostgreSQL.
- Autenticação ainda não implementada.
- Não há RBAC real por perfis de utilizador.
- Human review é simulado por endpoint, não por workflow completo.
- O MCP server está separado e opcional.
- A avaliação ainda usa casos pequenos.
- Legal citations usam chunks e labels `[S1]`, não citações legais perfeitas por artigo/parágrafo.

Estas limitações são boas para discutir em entrevistas, porque mostram consciência de produção.
