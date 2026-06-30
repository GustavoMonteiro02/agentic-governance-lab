# 06 — Tools, MCP, guardrails e human-in-the-loop

## 1. Tool Calling Layer

Ficheiro:

```text
src/agent/tools.py
```

O projeto define tools internas como funções Python tipadas.

Tools atuais:

```text
search_documents
classify_ai_system
generate_checklist
```

## Porque usar tools?

Um LLM sozinho gera texto. Uma tool executa uma ação concreta.

Exemplo:

```text
LLM: "Devias pesquisar documentos relevantes."
Tool: search_documents(query=..., filters=...) realmente pesquisa no Qdrant.
```

Isto torna o agente mais confiável.

## Tool 1 — search_documents

Input:

```python
SearchDocumentsInput
```

Campos:

```text
query
top_k
candidate_k
retrieval_mode
filters
```

O que faz:

```text
chama RagPipeline.retrieve()
devolve context, sources, retrieval_strategy e applied_filters
```

Esta é a ponte entre agent e RAG.

## Tool 2 — classify_ai_system

Input:

```python
ClassifyAiSystemInput(system_description)
```

É uma classificação rule-based inicial.

Não é a decisão final. Serve para orientar retrieval e risk hints.

Exemplos de sinais:

| Sinal | Possível topic/risk hint |
|---|---|
| recruitment, CV screening | high_risk_ai |
| meeting, recording, transcript | privacy/transparency |
| biometric identification | high/prohibited dependendo do contexto |
| chatbot, assistant | transparency |

## Tool 3 — generate_checklist

Transforma:

```text
assessment.obligations
assessment.missing_information
```

em checklist acionável.

Isto é importante porque o projeto não fica só informativo; começa a aproximar-se de automation/workflow.

## 2. MCP Server próprio

Ficheiro:

```text
mcp_server/ai_law_mcp_server.py
```

MCP significa **Model Context Protocol**.

No projeto, o MCP server expõe as tools para outros clientes compatíveis com MCP.

Tools MCP:

```text
search_ai_law_documents
classify_ai_system_risk
list_ai_governance_sources
```

## Como correr MCP

```bash
pip install -r requirements-mcp.txt
python -m mcp_server.ai_law_mcp_server
```

## Porque MCP é importante para portfolio

Sem MCP:

```text
As tools só existem dentro da tua aplicação.
```

Com MCP:

```text
Outros agentes/clientes podem descobrir e chamar as tuas tools de forma padronizada.
```

Isto demonstra:

- agent interoperability.
- tool standardization.
- enterprise integration thinking.
- separação entre host e tool server.

## Diferença entre Tool Layer e MCP Server

| Conceito | Onde vive | Para que serve |
|---|---|---|
| Tool Layer | `src/agent/tools.py` | O agente interno chama estas funções |
| MCP Server | `mcp_server/ai_law_mcp_server.py` | Expõe ferramentas para clientes externos |

O MCP server reutiliza `AgentToolRegistry`, ou seja, não duplica lógica.

## 3. Guardrails

Ficheiro:

```text
src/guardrails.py
```

Classe:

```python
GuardrailEngine
```

Tipos de guardrails atuais:

```text
input guardrails
output guardrails
human review decision
```

## Input guardrails

Função:

```python
check_input(text)
```

Deteta padrões como:

```text
ignore previous instructions
system prompt
reveal your prompt
bypass
jailbreak
give me legal advice
should i ignore the law
```

Resultado:

```json
{
  "blocked": false,
  "warnings": ["Possible prompt-injection..."],
  "requires_human_review": true
}
```

Atualmente o sistema não bloqueia automaticamente; ele sinaliza e recomenda revisão.

## Output guardrails

Função:

```python
check_rag_answer(answer, sources)
```

Verifica:

1. Se não há sources, a resposta não deve fazer factual legal claims.
2. Se há sources, deve citar `[S1]`, `[S2]`.
3. Deve incluir disclaimer de não legal advice.
4. Não deve usar linguagem demasiado confiante.

Frases perigosas:

```text
definitely compliant
guaranteed compliant
you are safe
no risk at all
```

## Porque guardrails são importantes neste projeto

O domínio é sensível: AI laws, GDPR, compliance, governance.

Sem guardrails, o modelo podia responder:

```text
"Sim, está totalmente legal e compliant."
```

Isso seria perigoso.

Com guardrails, a resposta fica mais responsável:

```text
"Com base nos documentos indexados, há pontos a rever. Isto não é aconselhamento jurídico."
```

## 4. Human-in-the-loop

Human-in-the-loop significa que o sistema recomenda ou exige revisão humana em casos sensíveis.

Função:

```python
build_review_decision()
```

Critérios:

```text
warnings de guardrails
confidence < 0.65
risk_level = high/prohibited/critical
```

Output:

```json
{
  "required": true,
  "reasons": ["Confidence below 0.65."],
  "recommended_reviewer": "AI governance / legal / compliance reviewer",
  "status": "pending_review"
}
```

## Review endpoint

Endpoint:

```text
POST /reviews/decision
```

Input:

```json
{
  "trace_id": "...",
  "approved": true,
  "reviewer": "human_reviewer",
  "notes": "Reviewed and accepted for demo."
}
```

Guarda em:

```text
data/reviews.jsonl
```

E adiciona evento à trace:

```text
human_review_submitted
```

## Porque isto demonstra skill de agentes

Muitos projetos de agentes só mostram autonomia. Este mostra controlo.

Em empresas, agentes precisam de:

- aprovação humana para ações sensíveis;
- audit trail;
- explicabilidade;
- regras de segurança;
- fallback em caso de incerteza.

## 5. Como explicar isto numa entrevista

Podes dizer:

> I separated reasoning from action. The agent does not directly improvise everything. It calls typed Python tools for classification, retrieval and checklist generation. These tools are also exposed through a custom MCP server, making the project MCP-ready. Around this execution I added guardrails and human-review decisions so the system can fail safely in sensitive AI governance/legal contexts.
