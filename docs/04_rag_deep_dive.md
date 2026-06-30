# 04 — RAG Deep Dive: documentos, embeddings, Qdrant, hybrid search e reranking

## O que é RAG neste projeto

RAG significa **Retrieval-Augmented Generation**.

A ideia é:

```text
Em vez do LLM responder só com memória interna,
ele recebe contexto recuperado de documentos indexados.
```

Neste projeto:

```text
Pergunta do user
  -> procurar chunks relevantes no Qdrant
  -> construir contexto com fontes
  -> Gemini responde usando apenas esse contexto
```

## Pipeline completo

![Pipeline RAG](images/rag_pipeline.png)

## 1. Fontes documentais

As fontes iniciais vivem em:

```text
data/sources.json
```

Cada fonte tem metadados:

```json
{
  "id": "eu_ai_act_2024",
  "title": "EU AI Act - Regulation (EU) 2024/1689",
  "category": "law",
  "document_type": "regulation",
  "source_type": "official_law",
  "jurisdiction_code": "EU",
  "publisher": "EUR-Lex / Official Journal of the European Union",
  "year": 2024,
  "official": true,
  "legal_status": "binding",
  "topics": ["ai_act", "prohibited_practices", "high_risk_ai"]
}
```

Estes metadados são fundamentais. Sem eles, o RAG só sabe procurar por similaridade. Com metadados, podemos perguntar:

```text
Só documentos EU
Só leis binding
Só AI Act
Só frameworks NIST
Só documentos com topic=privacy
```

## 2. Download e extração

Scripts:

```text
scripts/download_sources.py
scripts/ingest_rag.py
```

Módulo:

```text
src/rag/loaders.py
```

O downloader:

- Usa headers de browser para evitar 403.
- Suporta PDF, HTML e TXT/Markdown.
- Valida se o conteúdo não está vazio.
- Remove downloads antigos inválidos.
- Usa fallback URLs quando existirem.

Funções importantes:

```python
load_sources()
download_source()
extract_pdf_text()
extract_html_text()
extract_plain_text()
extract_text()
```

## 3. Limpeza e chunking

Módulo:

```text
src/rag/chunking.py
```

Problema inicial:

```text
Chunks começavam a meio de palavras, por exemplo "nizational".
```

Isto acontecia porque PDFs podem extrair texto com quebras estranhas e o chunker antigo cortava por caracteres.

Agora o chunker faz:

```text
clean_text()
  -> remove caracteres nulos
  -> junta palavras com hífen partido por linha
  -> normaliza whitespace
  -> preserva melhor frases

split_text()
  -> tenta cortar por frase
  -> se não der, corta por pontuação
  -> se não der, corta por espaço
  -> move o início do overlap para uma word boundary
```

Configuração atual:

```text
chunk_size = 1400 caracteres
overlap = 220 caracteres
```

### Porque existe overlap?

Sem overlap, uma ideia pode ficar partida em dois chunks:

```text
chunk 1 termina: "High-risk AI systems shall..."
chunk 2 começa: "...implement risk management systems"
```

Com overlap, parte do contexto repete-se, melhorando retrieval.

## 4. Embeddings

Provider:

```text
src/providers/gemini_provider.py
```

Config:

```text
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSIONALITY=768
```

Um embedding é uma representação numérica de significado.

Exemplo conceptual:

```text
"high-risk AI systems"
  -> [0.031, -0.088, 0.442, ...]
```

Quando duas frases têm significados parecidos, os vetores ficam próximos.

## 5. Qdrant Vector Store

Módulo:

```text
src/rag/vector_store.py
```

Qdrant guarda pontos. Cada point tem:

```text
id
vector
payload
```

No projeto:

```text
id = UUID gerado por source_id + chunk_index
vector = embedding Gemini
payload = texto + metadados
```

Payload exemplo:

```json
{
  "source_id": "nist_ai_rmf_1_0",
  "title": "NIST AI Risk Management Framework 1.0",
  "category": "framework",
  "jurisdiction_code": "US",
  "year": 2023,
  "topics": ["risk_management", "govern", "map", "measure", "manage"],
  "chunk_index": 7,
  "text": "..."
}
```

## 6. Payload indexes

`ensure_payload_indexes()` cria índices para campos como:

```text
source_id
category
document_type
source_type
jurisdiction_code
region
publisher
language
legal_status
topics
year
page_start
page_end
```

Isto torna filtros mais rápidos e demonstra metadata-aware RAG.

## 7. Metadata filters

Modelo:

```text
src/schemas.py -> RagFilters
```

Campos:

```text
source_id
category
document_type
source_type
jurisdiction_code
region
publisher
language
legal_status
topic
year_from
year_to
```

A função `cleaned()` remove filtros vazios.

Isto evita enviar campos vazios para o Qdrant.

## 8. Dense vector search

Função:

```python
QdrantVectorStore.search()
```

Entrada:

```text
query_embedding
top_k
metadata_filters
```

Saída:

```text
lista de SearchResult com vector_score
```

É bom para perguntas sem palavras exatas, por exemplo:

```text
"What governance controls should I apply?"
```

Mesmo que o documento não diga exatamente “governance controls”, pode recuperar chunks sobre govern/map/measure/manage.

## 9. Lexical keyword search

Função:

```python
QdrantVectorStore.keyword_search()
```

Isto faz uma pesquisa lexical simples sobre payloads do Qdrant.

Usa:

- Tokenização.
- Stopwords.
- Frequência de termos.
- Fórmula BM25-like.

É bom para termos legais exatos:

```text
Article
prohibited
biometric
GDPR
high-risk
```

## 10. Hybrid retrieval

No `RagPipeline.retrieve()`:

```text
1. Dense candidates = store.search()
2. Keyword candidates = store.keyword_search()
3. candidates = _fuse_dense_and_keyword()
```

A fusão usa **Reciprocal Rank Fusion**.

Ideia simplificada:

```text
score = 1 / (rrf_k + rank)
```

Se um chunk aparece bem nos dois rankings, acumula pontos.

## 11. Hybrid reranking

Módulo:

```text
src/rag/hybrid_reranker.py
```

Depois do Qdrant encontrar candidatos, o reranker reordena.

Sinais usados:

| Sinal | Origem | O que mede |
|---|---|---|
| vector_score | Qdrant | Similaridade semântica |
| metadata_score | Código determinístico | Match com title/topics/source/filters |
| reranker_score | Gemini | Relevância query + chunk |

Score final:

```text
hybrid_score = vector_weight * vector_score
             + metadata_weight * metadata_score
             + reranker_weight * reranker_score
```

Pesos por defeito:

```text
vector_weight = 0.55
metadata_weight = 0.20
reranker_weight = 0.25
```

## 12. LLM reranker

O LLM reranker recebe:

```text
query
candidate chunks com metadados e preview
```

E devolve JSON:

```json
{
  "scores": [
    {"id": "R1", "score": 0.85, "reason": "directly answers the question"}
  ]
}
```

Isto melhora casos em que vector search traz chunks parecidos, mas não os mais úteis.

## 13. Context builder

A função `_build_context_and_sources()` cria duas coisas:

### Context para o LLM

```text
[S1] EU AI Act | chunk 10
Scores: hybrid_score=... vector_score=...
Metadata: source_id=... category=... year=...

<texto do chunk>
```

### Sources para a UI

```json
{
  "label": "S1",
  "title": "EU AI Act",
  "source_id": "eu_ai_act_2024",
  "hybrid_score": 0.88,
  "vector_score": 0.96,
  "keyword_score": 0.93,
  "metadata_score": 0.73,
  "reranker_score": 0.85,
  "preview": "..."
}
```

## 14. Answer generation

O system prompt do RAG diz:

```text
Use ONLY the provided context.
If the answer is not in the context, say documents do not contain enough information.
Do not pretend to provide legal advice.
Cite source labels like [S1] or [S2].
```

Isto reduz hallucinations.

## 15. O que acontece quando não há fontes

Se não houver candidates:

```text
I could not find matching indexed documents...
```

A trace mostra:

```text
dense=0
keyword=0
candidates=0
reranker=skipped_no_candidates
```

Isto é útil para debug. Pode significar:

- Ingestão não foi feita.
- Qdrant está vazio.
- Filtros incompatíveis.
- Collection errada.
- Query demasiado específica.

## 16. Porque isto é melhor do que RAG simples

RAG simples:

```text
embedding -> vector search -> top 5 -> answer
```

Este projeto:

```text
embedding
+ metadata filters
+ dense search
+ lexical search
+ rank fusion
+ metadata scoring
+ LLM reranking
+ guardrails
+ traces
+ source score visualization
```

Isto demonstra pesquisa avançada e engenharia de RAG real.
