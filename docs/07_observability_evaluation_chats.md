# 07 — Observability, traces, evaluation system e saved chats

## 1. Observability / Tracing

Ficheiro:

```text
src/observability/tracing.py
```

Classe:

```python
TraceLogger
```

Objetivo:

```text
Registar o que aconteceu durante cada run.
```

Sem traces, o projeto parece uma caixa preta.

Com traces, consegues responder:

- Que endpoint foi usado?
- Que pergunta entrou?
- Que tool foi chamada?
- Quantas sources foram encontradas?
- Que guardrails dispararam?
- Qual foi o risk level?
- A resposta exigiu human review?
- Quanto tempo demorou?

## Tipos de runs

```text
normal_chat
rag_chat
agent_analysis
document_upload
evaluation
```

## Estrutura de uma trace

Cada trace guarda:

```json
{
  "run_id": "...",
  "run_type": "rag_chat",
  "status": "success",
  "started_at": 123456,
  "duration_ms": 2040,
  "inputs": {...},
  "events": [...],
  "output": {...},
  "error": null
}
```

Fica guardado em:

```text
data/traces/{run_id}.json
```

## Eventos da trace

Eventos comuns:

```text
run_started
guardrail_input
retrieval
run_steps
tool_call
structured_assessment
guardrail_output
human_review_decision
final_assessment
human_review_submitted
```

## Trace list vs trace detail

Endpoints:

```text
GET /traces
GET /traces/{run_id}
GET /traces/{run_id}/view
```

`/traces` devolve resumo.

`/traces/{run_id}` devolve raw JSON.

`/traces/{run_id}/view` devolve uma versão legível com timeline.

## Porque existe `/view`?

Raw trace é boa para debugging técnico, mas difícil para UI.

Readable view transforma eventos em:

```json
{
  "index": 3,
  "label": "Retrieval strategy",
  "status": "ok",
  "details": "mode=hybrid · dense=25 · keyword=25 · candidates=25"
}
```

Isto torna a UI mais fácil de perceber.

## 2. Saved Chats

Ficheiro:

```text
src/chat_store.py
```

Classe:

```python
ChatStore
```

Diretório:

```text
data/chats/
```

Cada conversa é um JSON.

## O que cada mensagem pode guardar

```text
role
content
mode
meta
sources
applied_filters
retrieval_strategy
guardrails
human_review
tool_calls
run_steps
trace_id
is_error
created_at
```

Isto é mais rico do que guardar apenas texto.

Permite voltar a uma conversa e ver:

- resposta;
- fontes usadas;
- scores;
- tool calls;
- trace associada;
- guardrails;
- human review.

## Endpoints de conversas

```text
POST   /conversations
GET    /conversations
GET    /conversations/{conversation_id}
POST   /conversations/{conversation_id}/messages
PATCH  /conversations/{conversation_id}
DELETE /conversations/{conversation_id}
POST   /conversations/{conversation_id}/clear
```

## 3. Evaluation System

Ficheiro:

```text
src/evaluation/runner.py
```

Casos de teste:

```text
evals/questions.json
```

Resultados:

```text
data/eval_results/
```

## Tipos de evaluation cases

### RAG case

```json
{
  "id": "ai_act_high_risk",
  "type": "rag",
  "question": "What does the EU AI Act say about high-risk AI systems?",
  "expected_source_ids": ["eu_ai_act_2024"],
  "must_contain_any": ["high-risk", "risk management", "obligations"],
  "filters": {"source_id": "eu_ai_act_2024"}
}
```

Checks:

```text
source_hit
contains_any_expected_term
has_sources
```

### Agent case

```json
{
  "id": "agent_recruitment_ai",
  "type": "agent",
  "system_description": "An AI system screens candidates...",
  "expected_risk_levels": ["high", "unknown"],
  "expected_source_ids": ["eu_ai_act_2024"]
}
```

Checks:

```text
source_hit
risk_level_expected
structured_output_valid
has_sources
```

## Evaluation summary

O sistema calcula:

```text
total
passed
failed
pass_rate
avg_latency_ms
max_latency_ms
by_type
```

## Export

Endpoint:

```text
GET /evals/results/{run_id}/export?format=json|csv|md
```

Formatos:

- JSON: completo e programático.
- CSV: fácil de abrir em Excel.
- Markdown: bom para README/report.

## Nota importante sobre expected_source_ids

Os `expected_source_ids` devem corresponder exatamente aos IDs em `data/sources.json`.

Exemplo correto:

```text
gdpr_2016_679
```

Se um evaluation case usar `gdpr_2016`, pode falhar mesmo com o retrieval correto, porque o ID não bate exatamente. Este é um bom exemplo de como evaluations ajudam a encontrar inconsistências de dados.

## 4. Como isto ajuda em entrevistas

Podes dizer:

> I added observability and evaluation because agent systems are hard to debug. Each run creates a trace with inputs, tool calls, retrieval statistics, guardrail warnings, final risk level and human-review decision. I also built an evaluation dashboard with pass/fail checks, source-hit validation, latency metrics and export to JSON/CSV/Markdown.

## 5. Relação entre chats e traces

Um chat guarda a experiência do utilizador.

Uma trace guarda a execução interna.

```text
Chat message
  -> mostra o que o user viu
  -> tem trace_id

Trace
  -> mostra o que o backend fez
  -> tem eventos, metrics e payloads
```

Isto é exatamente a diferença entre **UX history** e **system observability**.
