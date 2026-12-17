from typing import Any, Dict, List


class LawGuidanceAdvisor:
    """Recommend the legal/regulatory scope for users who do not know which laws to select.

    This is intentionally rules-based and transparent: it does not pretend to be legal advice.
    It chooses a broad evidence scope and explains why the documents/frameworks are relevant.
    The RAG query still retrieves the actual evidence from indexed sources.
    """

    def recommend(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        text = " ".join(str(profile.get(key, "")) for key in [
            "name", "purpose", "description", "users", "data_categories", "deployment_context", "risk_notes", "question",
        ]).lower()

        signals: List[str] = []
        sources: List[Dict[str, str]] = []
        topics: List[str] = []

        def add_source(source_id: str, title: str, reason: str) -> None:
            if source_id not in {item["source_id"] for item in sources}:
                sources.append({"source_id": source_id, "title": title, "reason": reason})

        # Geographic / legal context.
        eu_context = any(term in text for term in [" eu ", "europe", "european", "portugal", "lisbon", "gdpr", "ai act"])
        if eu_context:
            add_source("eu_ai_act_2024", "EU AI Act", "The deployment context appears to be European or EU-facing.")
            add_source("gdpr_2016_679", "GDPR", "The system may process personal data or operate in an EU context.")
            signals.append("EU deployment or EU-facing context detected")
        else:
            add_source("nist_ai_rmf_1_0", "NIST AI RMF", "No clear jurisdiction was provided, so a governance framework is a safe baseline.")
            add_source("oecd_ai_principles_2024", "OECD AI Principles", "Useful international baseline when jurisdiction is unclear.")
            signals.append("No explicit jurisdiction detected")

        # Personal data / privacy.
        if any(term in text for term in ["personal", "cv", "candidate", "employee", "customer", "patient", "health", "contact", "email", "gdpr", "biometric"]):
            add_source("gdpr_2016_679", "GDPR", "The description suggests personal data or identifiable individuals.")
            topics.extend(["personal_data", "privacy", "data_protection"])
            signals.append("Personal data or identifiable individuals detected")

        # AI Act high-risk domains.
        if any(term in text for term in ["recruit", "candidate", "employment", "cv", "hiring", "education", "credit", "loan", "insurance", "health", "medical", "law enforcement", "border", "critical infrastructure"]):
            add_source("eu_ai_act_2024", "EU AI Act", "The use case may affect employment, education, access to services, health, safety or other high-impact areas.")
            topics.extend(["high_risk_ai", "human_oversight", "transparency"])
            signals.append("Potential high-impact/high-risk AI domain detected")

        # GenAI.
        if any(term in text for term in ["generative", "genai", "llm", "chatbot", "summar", "content", "transcript", "assistant", "copilot"]):
            add_source("nist_genai_profile_600_1", "NIST Generative AI Profile", "The description suggests generative AI or LLM behavior.")
            topics.extend(["generative_ai", "synthetic_content", "trustworthy_ai"])
            signals.append("Generative AI / LLM behavior detected")

        # Always include a governance framework as a control baseline.
        add_source("nist_ai_rmf_1_0", "NIST AI RMF", "Provides governance, risk mapping, measurement and management controls.")
        add_source("oecd_ai_principles_2024", "OECD AI Principles", "Provides responsible AI principles for transparency, accountability and human rights.")

        unique_topics = []
        for topic in topics:
            if topic not in unique_topics:
                unique_topics.append(topic)

        # Keep strict filters empty by default. This avoids accidentally excluding useful sources
        # when the user does not know which law/framework applies.
        recommended_filters = {
            "jurisdiction_code": "",
            "source_id": "",
            "category": "",
            "topic": "",
        }

        source_titles = ", ".join(item["title"] for item in sources)
        recommended_question = (
            "Assess this AI system using the most relevant AI governance sources. "
            f"Prioritize these recommended sources where applicable: {source_titles}. "
            "Identify likely legal/governance obligations, uncertainty, missing information, evidence, and whether human review is required."
        )

        return {
            "selection_mode": "auto_recommended",
            "not_legal_advice": True,
            "recommended_sources": sources,
            "recommended_topics": unique_topics,
            "recommended_filters": recommended_filters,
            "recommended_question": recommended_question,
            "risk_signals": signals,
            "missing_inputs": self._missing_inputs(profile),
            "explanation": (
                "The user does not need to choose laws manually. The system recommends a broad legal and governance scope, "
                "then lets RAG retrieve the most relevant evidence from indexed documents."
            ),
        }

    def _missing_inputs(self, profile: Dict[str, Any]) -> List[str]:
        missing: List[str] = []
        for key, label in [
            ("deployment_context", "deployment region or jurisdiction"),
            ("data_categories", "data categories processed"),
            ("users", "users or impacted people"),
            ("risk_notes", "known decision impact or risk notes"),
        ]:
            if not str(profile.get(key) or "").strip():
                missing.append(label)
        return missing
