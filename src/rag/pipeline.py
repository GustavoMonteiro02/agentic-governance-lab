from typing import Any, Dict, List

from src.providers.gemini_provider import GeminiProvider
from src.rag.vector_store import QdrantVectorStore
from src.schemas import ChatMessage


RagAnswer = Dict[str, Any]


class RagPipeline:
    def __init__(self) -> None:
        self.provider = GeminiProvider()
        self.store = QdrantVectorStore()

    def answer(self, question: str, top_k: int = 5) -> RagAnswer:
        query_embedding = self.provider.embed_query(question)
        results = self.store.search(query_embedding=query_embedding, top_k=top_k)

        if not results:
            return {
                "answer": "I could not find any indexed documents. Run the ingestion script first.",
                "sources": [],
            }

        context_blocks: List[str] = []
        sources: List[Dict[str, Any]] = []

        for index, result in enumerate(results, start=1):
            source_label = f"S{index}"
            context_blocks.append(
                f"[{source_label}] {result['title']} | chunk {result['chunk_index']} | "
                f"score {result['score']:.4f}\n{result['text']}"
            )
            sources.append(
                {
                    "label": source_label,
                    "title": result["title"],
                    "url": result["url"],
                    "chunk_index": result["chunk_index"],
                    "score": result["score"],
                    "preview": result["text"][:350],
                }
            )

        context = "\n\n---\n\n".join(context_blocks)

        system_prompt = """
You are a careful AI governance and AI regulation assistant.
Use ONLY the provided context to answer.
If the answer is not in the context, say that the indexed documents do not contain enough information.
Do not pretend to provide legal advice.
When making a claim, cite the source labels like [S1] or [S2].
Answer clearly and practically.
""".strip()

        user_prompt = f"""
Question:
{question}

Context:
{context}
""".strip()

        answer = self.provider.chat(
            [
                ChatMessage(role="system", content=system_prompt),
                ChatMessage(role="user", content=user_prompt),
            ]
        )

        return {"answer": answer, "sources": sources}
