from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from src.rag.pipeline import RagPipeline


class SearchDocumentsInput(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=10)
    candidate_k: int = Field(default=25, ge=1, le=80)
    retrieval_mode: str = Field(default="hybrid")
    filters: Dict[str, Any] = Field(default_factory=dict)


class ClassifyAiSystemInput(BaseModel):
    system_description: str = Field(min_length=1)


class GenerateChecklistInput(BaseModel):
    assessment: Dict[str, Any]


class AgentToolRegistry:
    """Tool layer used by the LangGraph orchestrator and MCP server.

    Tools are deterministic Python functions with typed inputs. This keeps the
    agent reliable and makes the tool layer testable outside the LLM.
    """

    def __init__(self, rag_pipeline: Optional[RagPipeline] = None) -> None:
        self.rag_pipeline = rag_pipeline or RagPipeline()

    def search_documents(self, args: SearchDocumentsInput) -> Dict[str, Any]:
        retrieval = self.rag_pipeline.retrieve(
            question=args.query,
            top_k=args.top_k,
            candidate_k=args.candidate_k,
            metadata_filters=args.filters,
            retrieval_mode=args.retrieval_mode,
            use_reranker=True,
        )
        return {
            "context": retrieval["context"],
            "sources": retrieval["sources"],
            "retrieval_strategy": retrieval["retrieval_strategy"],
            "applied_filters": retrieval["applied_filters"],
        }

    def classify_ai_system(self, args: ClassifyAiSystemInput) -> Dict[str, Any]:
        text = args.system_description.lower()
        signals: List[str] = []
        risk_level = "unknown"
        governance_topics: List[str] = []

        prohibited_terms = [
            "social scoring",
            "subliminal",
            "exploit vulnerabilities",
            "biometric categorisation",
            "biometric categorization",
            "emotion recognition at work",
            "emotion recognition in school",
        ]
        high_risk_terms = [
            "employment",
            "recruitment",
            "candidate screening",
            "cv screening",
            "credit",
            "education",
            "school",
            "law enforcement",
            "border",
            "biometric identification",
            "medical device",
            "critical infrastructure",
            "insurance",
            "public services",
        ]
        privacy_terms = [
            "meeting",
            "record",
            "recording",
            "transcript",
            "transcription",
            "audio",
            "voice",
            "video",
            "employee",
            "customer",
            "personal data",
            "insights",
            "analytics",
            "monitoring",
        ]
        transparency_terms = ["chatbot", "assistant", "recommendation", "summarization", "summary", "decision support"]

        for term in prohibited_terms:
            if term in text:
                signals.append(term)
                risk_level = "prohibited"
                governance_topics.append("prohibited_practices")

        if risk_level != "prohibited":
            for term in high_risk_terms:
                if term in text:
                    signals.append(term)
                    risk_level = "high"
                    governance_topics.append("high_risk_ai")

        for term in privacy_terms:
            if term in text:
                signals.append(term)
                if "privacy" not in governance_topics:
                    governance_topics.append("privacy")
                if risk_level == "unknown":
                    risk_level = "medium"

        for term in transparency_terms:
            if term in text:
                signals.append(term)
                if "transparency" not in governance_topics:
                    governance_topics.append("transparency")
                if risk_level == "unknown":
                    risk_level = "medium"

        if risk_level == "unknown":
            risk_level = "low"
            governance_topics.append("general_governance")

        # Remove duplicates while preserving order.
        deduped_signals = list(dict.fromkeys(signals))
        deduped_topics = list(dict.fromkeys(governance_topics))

        return {
            "risk_level_hint": risk_level,
            "signals": deduped_signals,
            "governance_topics": deduped_topics,
            "note": "Rule-based pre-classification only; final answer must be grounded in retrieved documents.",
        }

    def generate_checklist(self, args: GenerateChecklistInput) -> Dict[str, Any]:
        assessment = args.assessment
        obligations = assessment.get("obligations", []) or []
        missing = assessment.get("missing_information", []) or []

        checklist = []
        for obligation in obligations:
            checklist.append(
                {
                    "item": obligation.get("title", "Review obligation"),
                    "evidence_needed": obligation.get("description", "Document supporting evidence."),
                    "status": "todo",
                    "source_labels": obligation.get("source_labels", []),
                }
            )

        for item in missing:
            checklist.append(
                {
                    "item": f"Collect missing information: {item.get('field', 'unknown')}",
                    "evidence_needed": item.get("reason", "Needed to improve assessment confidence."),
                    "status": "todo",
                    "source_labels": [],
                }
            )

        return {"checklist": checklist}
