from typing import Any, Dict, List, Optional
from uuid import uuid4
import time

from src.agent.orchestrator import GovernanceAgentOrchestrator
from src.schemas import RagFilters


class MultiAgentReviewOrchestrator:
    """Lightweight multi-agent review mode.

    It uses specialised perspectives rather than independent LLM workers to keep the
    project simple, reproducible and cheap. Each specialist calls the same robust
    GovernanceAgentOrchestrator with a focused question.
    """

    SPECIALISTS = [
        {
            "name": "AI Act Agent",
            "focus": "Identify AI Act risk category, prohibited/high-risk concerns, transparency duties and human oversight obligations.",
        },
        {
            "name": "GDPR Agent",
            "focus": "Identify personal data, lawful basis, data minimisation, automated decision-making and privacy risks.",
        },
        {
            "name": "NIST Governance Agent",
            "focus": "Suggest governance, measurement, mapping and risk-management controls using NIST AI RMF concepts.",
        },
        {
            "name": "Critic Agent",
            "focus": "Find unsupported claims, missing information, uncertainty and cases that require human/legal review.",
        },
    ]

    def __init__(self, base_agent: Optional[GovernanceAgentOrchestrator] = None) -> None:
        self.base_agent = base_agent or GovernanceAgentOrchestrator()

    def review(
        self,
        system_description: str,
        question: Optional[str] = None,
        top_k: int = 4,
        candidate_k: int = 25,
        retrieval_mode: str = "hybrid",
        filters: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        review_id = f"multi_{int(time.time())}_{uuid4().hex[:8]}"
        started_at = time.time()
        specialist_results: List[Dict[str, Any]] = []
        all_sources: List[Dict[str, Any]] = []
        risk_votes: List[str] = []
        warnings: List[str] = []

        for specialist in self.SPECIALISTS:
            focused_question = (
                f"{specialist['focus']}\n\n"
                f"User question: {question or 'Provide a governance assessment of this AI system.'}\n\n"
                "Return practical findings with citations from the retrieved context."
            )
            result = self.base_agent.analyze(
                system_description=system_description,
                question=focused_question,
                top_k=top_k,
                candidate_k=candidate_k,
                retrieval_mode=retrieval_mode,
                filters=filters or {},
            )
            specialist_results.append({
                "agent": specialist["name"],
                "focus": specialist["focus"],
                "answer": result.answer,
                "risk_level": result.assessment.risk_level,
                "confidence": result.assessment.confidence,
                "sources": [source.model_dump() if hasattr(source, "model_dump") else source for source in result.sources],
                "human_review": result.human_review.model_dump(),
                "trace_id": result.trace_id,
            })
            risk_votes.append(result.assessment.risk_level)
            warnings.extend(result.human_review.reasons)
            for source in result.sources:
                src = source.model_dump() if hasattr(source, "model_dump") else source
                if src.get("source_id") not in {s.get("source_id") for s in all_sources}:
                    all_sources.append(src)

        final_risk = self._aggregate_risk(risk_votes)
        final_answer = self._compose_final_answer(system_description, specialist_results, final_risk)
        return {
            "review_id": review_id,
            "run_type": "multi_agent_review",
            "duration_ms": int((time.time() - started_at) * 1000),
            "system_description": system_description,
            "question": question,
            "final_risk_level": final_risk,
            "final_answer": final_answer,
            "specialist_results": specialist_results,
            "sources": all_sources,
            "human_review_recommended": final_risk in {"high", "prohibited", "unknown"} or bool(warnings),
            "warnings": sorted(set(warnings)),
        }

    def _aggregate_risk(self, risk_votes: List[str]) -> str:
        order = ["prohibited", "high", "medium", "low", "unknown"]
        normalized = [vote.lower() for vote in risk_votes if vote]
        for risk in order:
            if risk in normalized:
                return risk
        return "unknown"

    def _compose_final_answer(self, system_description: str, results: List[Dict[str, Any]], final_risk: str) -> str:
        lines = [
            "# Multi-agent governance review",
            "",
            f"**Overall risk signal:** {final_risk}",
            "",
            "## AI system reviewed",
            system_description,
            "",
            "## Specialist findings",
        ]
        for item in results:
            lines.extend([
                "",
                f"### {item['agent']}",
                f"- Risk vote: {item.get('risk_level')}"
                f" · confidence: {item.get('confidence')}",
                item.get("answer", "")[:1500],
            ])
        lines.extend([
            "",
            "## Final note",
            "This multi-agent review is a decision-support output, not legal advice. High-risk or uncertain cases should be reviewed by a qualified governance/legal reviewer.",
        ])
        return "\n".join(lines)
