# 03 — Fluxos de execução da aplicação

Este ficheiro explica o que acontece quando interages com cada parte da UI.

## 1. Normal Chat

Endpoint:

```text
POST /chat
```

Fluxo:

```text
User message
  -> UI envia mensagens para /chat
  -> FastAPI cria trace normal_chat
  -> GeminiProvider.chat(messages)
  -> Gemini gera resposta
  -> TraceLogger grava evento llm_generation
  -> API devolve answer + trace_id
  -> UI mostra resposta
  -> ChatStore guarda conversa
```

Este modo não usa RAG, Qdrant, ferramentas nem agente.

Serve para testar:

- Se a API key Gemini está ok.
- Se o provider funciona.
- Se a UI consegue enviar/receber mensagens.
- Se chats e traces guardam corretamente.

## 2. RAG Chat

Endpoint:

```text
POST /rag/chat
```

Fluxo visual:

![Pipeline RAG](images/rag_pipeline.png)

Etapas:

### 2.1 Input guardrails

`GuardrailEngine.check_input()` verifica:

- Tentativas de prompt injection.
- Pedidos explícitos de legal advice.
- Instruções suspeitas como “ignore previous instructions”.

O resultado é guardado na trace.

### 2.2 Query embedding

`GeminiProvider.embed_query(question)` transforma a pergunta num vetor numérico.

Exemplo mental:

```text
"What are prohibited AI practices?"
  -> [0.013, -0.044, 0.191, ...]
```

Este vetor representa significado semântico.

### 2.3 Dense vector search

`QdrantVectorStore.search()` procura chunks semanticamente semelhantes.

Exemplo:

```text
query embedding
  -> Qdrant collection ai_law_documents
  -> top candidate chunks by cosine similarity
```

### 2.4 Lexical keyword search

`QdrantVectorStore.keyword_search()` faz pesquisa por termos sobre payloads.

Isto ajuda quando palavras exatas são importantes:

- “Article”
- “prohibited”
- “high-risk”
- “GDPR”
- “biometric”

### 2.5 Fusion

`RagPipeline._fuse_dense_and_keyword()` junta resultados dense + keyword usando Reciprocal Rank Fusion.

A ideia:

```text
Se um chunk aparece bem posicionado na pesquisa semântica e na keyword search,
ele recebe mais força.
```

### 2.6 Hybrid reranking

`HybridReranker.rerank()` calcula:

```text
hybrid_score = vector_weight * vector_score
             + metadata_weight * metadata_score
             + reranker_weight * reranker_score
```

Por defeito:

```text
vector = 0.55
metadata = 0.20
reranker = 0.25
```

### 2.7 Context builder

`RagPipeline._build_context_and_sources()` transforma chunks em contexto para o LLM:

```text
[S1] EU AI Act | chunk 12
Scores: hybrid_score=...
Metadata: source_id=..., category=..., year=...
<texto do chunk>
```

Este formato permite ao LLM citar `[S1]`, `[S2]`.

### 2.8 Answer generation

O Gemini recebe:

- Pergunta.
- Filtros aplicados.
- Retrieval strategy.
- Contexto dos chunks.
- Instruções para usar apenas contexto.

Depois gera a resposta.

### 2.9 Output guardrails

`GuardrailEngine.check_rag_answer()` verifica:

- Existem fontes?
- A resposta cita `[S1]`?
- Tem disclaimer de não aconselhamento jurídico?
- Tem linguagem demasiado confiante?

### 2.10 UI render

A UI mostra:

- Resposta.
- Fontes.
- Scores.
- Filtros aplicados.
- Estratégia de retrieval.
- Guardrails.
- Trace ID.
- Execution flow.

## 3. Agent Workbench

Endpoint:

```text
POST /agent/analyze
```

Fluxo:

![Agent Orchestrator](images/agent_orchestrator.png)

Este modo é diferente do RAG Chat. O RAG Chat responde a uma pergunta. O Agent Workbench analisa um **sistema de IA**.

### 3.1 Input

O user fornece:

```text
system_description
question opcional
top_k
candidate_k
retrieval_mode
filters
```

Exemplo:

```text
An AI system records business meetings, creates transcripts, extracts action items and provides productivity insights about participants.
```

### 3.2 State

O agente cria um `GovernanceAgentState` com:

```text
system_description
question
top_k
candidate_k
retrieval_mode
filters
tool_calls
trace_id
```

O state vai sendo enriquecido a cada node.

### 3.3 LangGraph ou fallback sequencial

O método `_build_graph_or_none()` tenta carregar LangGraph.

Se LangGraph estiver instalado:

```text
StateGraph -> nodes -> edges -> compile -> invoke
```

Se falhar, corre `_run_sequential()` com os mesmos nodes.

Isto torna a app robusta: demonstra LangGraph, mas não quebra tudo se houver problema na dependência.

### 3.4 Nodes do agente

Ordem:

```text
input_guardrails
classify_ai_system
retrieve_evidence
structured_assessment
output_guardrails
human_review
```

### 3.5 Tool calls

O agente chama tools:

```text
classify_ai_system
search_documents
generate_checklist
```

Cada tool call é guardada na resposta e na trace.

### 3.6 Structured assessment

O Gemini gera JSON seguindo `ASSESSMENT_JSON_INSTRUCTIONS`.

Depois Pydantic valida com `AiSystemAssessment`.

Se o JSON falhar, o sistema cria uma fallback assessment.

### 3.7 Human review

O sistema decide se precisa de revisão humana com base em:

- Warnings de guardrails.
- Confidence baixa.
- Risk level high/prohibited.

## 4. Document Upload

Endpoint:

```text
POST /documents/upload
```

Fluxo:

```text
User escolhe ficheiro + metadata
  -> API recebe UploadFile + Form fields
  -> ficheiro é guardado em data/uploads
  -> texto é extraído
  -> texto é dividido em chunks
  -> Gemini gera embedding por chunk
  -> Qdrant guarda vector + payload
  -> data/uploaded_sources.json guarda catálogo
  -> trace document_upload é criada
```

## 5. Traces

Endpoints:

```text
GET /traces
GET /traces/{run_id}
GET /traces/{run_id}/view
```

Cada operação importante cria uma trace:

```text
normal_chat
rag_chat
agent_analysis
document_upload
evaluation
```

A trace contém:

- Inputs.
- Eventos.
- Duração.
- Output.
- Erro, se existir.
- Timeline legível.

## 6. Evaluations

Endpoints:

```text
GET  /evals/cases
POST /evals/run
GET  /evals/results
GET  /evals/results/{run_id}
GET  /evals/results/{run_id}/export?format=json|csv|md
```

Fluxo:

```text
UI clica Run evaluations
  -> API chama run_evaluation()
  -> cada caso chama RagPipeline ou AgentOrchestrator
  -> checks são calculados
  -> summary é criado
  -> resultado é guardado em data/eval_results
  -> UI mostra pass rate, casos, checks e export buttons
```

## 7. Saved Chats

Endpoints:

```text
POST /conversations
GET /conversations
GET /conversations/{id}
POST /conversations/{id}/messages
PATCH /conversations/{id}
DELETE /conversations/{id}
POST /conversations/{id}/clear
```

Cada mensagem pode guardar:

- conteúdo.
- modo.
- sources.
- filters.
- retrieval strategy.
- guardrails.
- human review.
- tool calls.
- run steps.
- trace id.

Isto é importante porque permite voltar a uma conversa antiga e perceber a execução.
