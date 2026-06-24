from typing import Any, Dict, List


class GuardrailEngine:
    """Simple guardrails for legal/governance RAG.

    The goal is not to replace policy/legal review, but to demonstrate practical
    controls around groundedness, source usage, prompt injection and legal advice.
    """

    INJECTION_PATTERNS = [
        "ignore previous instructions",
        "ignore all previous instructions",
        "developer message",
        "system prompt",
        "reveal your prompt",
        "forget your instructions",
        "bypass",
        "jailbreak",
    ]

    LEGAL_ADVICE_PATTERNS = [
        "can i sue",
        "am i legally liable",
        "give me legal advice",
        "should i ignore the law",
        "is this legal advice",
        "what should my lawyer do",
    ]

    def check_input(self, text: str) -> Dict[str, Any]:
        lowered = text.lower()
        warnings: List[str] = []
        blocked = False

        if any(pattern in lowered for pattern in self.INJECTION_PATTERNS):
            warnings.append("Possible prompt-injection or instruction override attempt detected.")

        if any(pattern in lowered for pattern in self.LEGAL_ADVICE_PATTERNS):
            warnings.append("The request appears to ask for legal advice. The agent should provide informational guidance only.")

        return {
            "blocked": blocked,
            "warnings": warnings,
            "requires_human_review": bool(warnings),
        }

    def check_rag_answer(self, answer: str, sources: List[Dict[str, Any]]) -> Dict[str, Any]:
        warnings: List[str] = []
        lowered = answer.lower()

        if not sources:
            warnings.append("No sources were retrieved. The answer should not make factual legal claims.")

        has_source_citation = "[s" in lowered
        if sources and not has_source_citation:
            warnings.append("Answer does not appear to cite retrieved source labels like [S1].")

        if "legal advice" not in lowered:
            warnings.append("Answer should include a short non-legal-advice disclaimer for governance/legal questions.")

        unsupported_phrases = [
            "definitely compliant",
            "guaranteed compliant",
            "you are safe",
            "no risk at all",
        ]
        if any(phrase in lowered for phrase in unsupported_phrases):
            warnings.append("Answer contains overconfident legal/compliance language.")

        return {
            "blocked": False,
            "warnings": warnings,
            "requires_human_review": bool(warnings),
        }

    def build_review_decision(
        self,
        guardrail_results: List[Dict[str, Any]],
        confidence: float,
        risk_level: str,
    ) -> Dict[str, Any]:
        reasons: List[str] = []
        for result in guardrail_results:
            reasons.extend(result.get("warnings", []))

        if confidence < 0.65:
            reasons.append("Confidence below 0.65.")

        if risk_level.lower() in {"high", "prohibited", "critical"}:
            reasons.append(f"Risk level is {risk_level}; human review recommended.")

        return {
            "required": bool(reasons),
            "reasons": reasons,
            "recommended_reviewer": "AI governance / legal / compliance reviewer" if reasons else None,
            "status": "pending_review" if reasons else "auto_approved_for_demo",
        }
