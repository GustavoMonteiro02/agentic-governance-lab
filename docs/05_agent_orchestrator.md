# 05 — Agent Orchestrator: LangGraph, state, tools e structured outputs

## Objetivo do Agent Workbench

O Agent Workbench responde a perguntas como:

```text
"Este sistema de IA é aceitável sob leis e governance de IA?"
```

Mas, em vez de simplesmente chamar RAG, ele executa uma cadeia de passos:

```text
input guardrails
  -> classificação preliminar
  -> retrieval documental
  -> avaliação estruturada
  -> checklist
  -> output guardrails
  -> decisão de revisão humana
```

Diagrama:

![Agent Orchestrator](images/agent_orchestrator.png)

## Ficheiros principais

```text
src/agent/orchestrator.py
src/agent/tools.py
src/agent/structured_outputs.py
src/agent/prompts.py
```

## State do agente

O state é definido como `GovernanceAgentState`.

Campos principais:

```text
system_description
question
top_k
candidate_k
retrieval_mode
filters
input_guardrails
classification
retrieval
assessment
checklist
output_guardrails
human_review
tool_calls
answer
trace_id
```

O state é como a memória de trabalho da execução.

Cada node recebe state, adiciona informação e devolve state atualizado.

## LangGraph

O método `_build_graph_or_none()` tenta criar um grafo:

```text
START
  -> input_guardrails
  -> classify_ai_system
  -> retrieve_evidence
  -> structured_assessment
  -> output_guardrails
  -> human_review
  -> END
```

Se LangGraph não estiver disponível, o projeto usa `_run_sequential()`.

Isto é uma decisão boa de engenharia porque:

- Demonstra LangGraph.
- Mantém a app resiliente.
- Evita quebrar a demo se a dependência tiver problema.

## Node 1 — Input guardrails

Função:

```python
_input_guardrails_node()
```

Faz:

```text
question + system_description
  -> GuardrailEngine.check_input()
  -> guarda warnings no state
  -> grava evento na trace
```

Exemplo de warning:

```text
Possible prompt-injection or instruction override attempt detected.
```

## Node 2 — Classificação preliminar

Função:

```python
_classify_node()
```

Tool chamada:

```python
classify_ai_system()
```

Esta classificação é rule-based, não é a decisão final.

Procura sinais como:

```text
recruitment
candidate screening
meeting
recording
transcript
personal data
biometric identification
school
law enforcement
critical infrastructure
```

Saída exemplo:

```json
{
  "risk_level_hint": "medium",
  "signals": ["meeting", "recording", "transcript"],
  "governance_topics": ["privacy", "transparency"],
  "note": "Rule-based pre-classification only..."
}
```

## Node 3 — Retrieve evidence

Função:

```python
_retrieve_node()
```

A parte importante: o agente não usa só a pergunta curta do user. Ele constrói uma query rica com `_build_retrieval_query()`.

Inclui:

```text
User question
AI system description
risk hint
detected signals
detected governance topics
AI Act terms
GDPR/privacy terms
NIST risk management terms
OECD principles terms
```

Isto resolve o problema de perguntas vagas como:

```text
"Is this okay by AI laws?"
```

A query real fica muito mais informativa para retrieval.

### Fallback de filtros

Se filtros impossíveis devolverem 0 fontes, o agente tenta uma pesquisa sem filtros.

Isto evita parecer que o agente “não sabe nada” quando o problema era apenas filtro incompatível.

## Node 4 — Structured assessment

Função:

```python
_assessment_node()
```

O Gemini recebe:

- system description.
- user question.
- rule-based classification.
- source summary.
- retrieved context.
- instruções para devolver JSON.

O JSON esperado é definido por `ASSESSMENT_JSON_INSTRUCTIONS`:

```json
{
  "system_summary": "short summary",
  "risk_level": "low|medium|high|prohibited|unknown",
  "confidence": 0.0,
  "likely_applicable_documents": ["EU AI Act"],
  "obligations": [
    {"title": "...", "description": "...", "source_labels": ["S1"], "confidence": 0.0}
  ],
  "missing_information": [
    {"field": "...", "reason": "..."}
  ],
  "recommended_next_steps": ["..."],
  "caveats": ["..."]
}
```

Depois é validado por Pydantic:

```python
AiSystemAssessment.model_validate(payload)
```

## Porque structured outputs são importantes

Sem structured outputs, a resposta seria texto livre.

Com structured outputs, conseguimos:

- Mostrar risk level na UI.
- Calcular human review.
- Gerar checklist.
- Avaliar automaticamente.
- Guardar resultados em JSON.
- Integrar com workflows futuros.

## Fallback assessment

Se o modelo devolver JSON inválido:

```python
_fallback_assessment()
```

Cria uma avaliação mínima:

- usa `risk_level_hint`.
- baixa confidence.
- inclui missing_information.
- recomenda revisão manual.

Isto é importante para robustez.

## Evidence augmentation

Função:

```python
_augment_assessment_with_evidence()
```

Esta função adiciona obrigações práticas quando há fontes.

Exemplos:

- Se o sistema envolve meeting/recording/transcript/personal data:
  - adiciona obrigação de avaliar impacto de privacidade.
- Se fontes NIST aparecem:
  - adiciona obrigação de aplicar risk-management controls.
- Se fontes AI Act aparecem:
  - adiciona obrigação de verificar categoria AI Act.

Isto combina:

```text
LLM structured output + deterministic business logic
```

Isto é uma boa prática: usar LLM para ambiguidade, usar código para regras previsíveis.

## Node 5 — Checklist

Tool:

```python
generate_checklist()
```

Transforma obligations + missing information em itens acionáveis:

```json
{
  "item": "Assess privacy and personal-data impacts",
  "evidence_needed": "Identify data categories...",
  "status": "todo",
  "source_labels": ["S1"]
}
```

## Node 6 — Output guardrails

Função:

```python
_output_guardrails_node()
```

Constrói resposta textual e verifica:

- Há fontes?
- Tem citações `[S1]`?
- Tem disclaimer de não legal advice?
- Usa linguagem demasiado confiante?

## Node 7 — Human review

Função:

```python
_human_review_node()
```

Chama:

```python
GuardrailEngine.build_review_decision()
```

Human review é requerido se:

```text
warnings existem
confidence < 0.65
risk_level in high/prohibited/critical
```

Resposta exemplo:

```json
{
  "required": true,
  "reasons": ["Confidence below 0.65."],
  "recommended_reviewer": "AI governance / legal / compliance reviewer",
  "status": "pending_review"
}
```

## AgentRunResponse

Output final:

```python
AgentRunResponse
```

Inclui:

```text
answer
assessment
run_steps
sources
tool_calls
guardrails
human_review
trace_id
retrieval_strategy
```

Isto é muito mais rico do que uma simples string.

## Como explicar numa entrevista

Podes dizer:

> The agent uses an explicit state graph. Each node has a responsibility: guard input, classify the AI system, retrieve evidence through a tool, generate a Pydantic-validated structured assessment, apply output guardrails and decide if human review is required. The RAG pipeline is used as a tool inside the agent, not as the entire agent.
