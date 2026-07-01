from typing import Any, Dict, List, Optional, TypedDict

from src.agent.prompts import AGENT_SYSTEM_PROMPT, ASSESSMENT_JSON_INSTRUCTIONS
from src.agent.structured_outputs import (
    AgentRunResponse,
    AgentToolCall,
    AiSystemAssessment,
    HumanReviewDecision,
    MissingInformation,
    Obligation,
)
from src.agent.tools import AgentToolRegistry, ClassifyAiSystemInput, GenerateChecklistInput, SearchDocumentsInput
from src.guardrails import GuardrailEngine
from src.grounding.groundedness import GroundednessChecker
from src.observability.tracing import TraceLogger
from src.providers.gemini_provider import GeminiProvider
from src.schemas import ChatMessage


class GovernanceAgentState(TypedDict, total=False):
    system_description: str
    question: str
    top_k: int
    candidate_k: int
    retrieval_mode: str
    filters: Dict[str, Any]
    input_guardrails: Dict[str, Any]
    classification: Dict[str, Any]
    retrieval: Dict[str, Any]
    assessment: Dict[str, Any]
    checklist: Dict[str, Any]
    output_guardrails: Dict[str, Any]
    human_review: Dict[str, Any]
    tool_calls: List[Dict[str, Any]]
    answer: str
    trace_id: str


class GovernanceAgentOrchestrator:
    """LangGraph-backed AI governance agent with sequential fallback.

    The graph is intentionally explicit and inspectable: classify -> retrieve ->
    assess -> guardrail -> human review. This is what recruiters expect to see
    in an agentic project: state, tools, routing and traceability.
    """

    def __init__(
        self,
        provider: Optional[GeminiProvider] = None,
        tools: Optional[AgentToolRegistry] = None,
        guardrails: Optional[GuardrailEngine] = None,
        trace_logger: Optional[TraceLogger] = None,
    ) -> None:
        self.provider = provider or GeminiProvider()
        self.tools = tools or AgentToolRegistry()
        self.guardrails = guardrails or GuardrailEngine()
        self.trace_logger = trace_logger or TraceLogger()
        self.groundedness_checker = GroundednessChecker()
        self.graph = self._build_graph_or_none()

    def analyze(
        self,
        system_description: str,
        question: Optional[str] = None,
        top_k: int = 5,
        candidate_k: int = 25,
        retrieval_mode: str = "hybrid",
        filters: Optional[Dict[str, Any]] = None,
        trace_id: Optional[str] = None,
    ) -> AgentRunResponse:
        run_id = trace_id or self.trace_logger.start_run(
            "agent_analysis",
            {
                "system_description": system_description,
                "question": question,
                "top_k": top_k,
                "candidate_k": candidate_k,
                "retrieval_mode": retrieval_mode,
                "filters": filters or {},
            },
        )

        state: GovernanceAgentState = {
            "system_description": system_description,
            "question": question or "Analyze this AI system for AI governance, AI Act, GDPR and risk-management obligations.",
            "top_k": top_k,
            "candidate_k": candidate_k,
            "retrieval_mode": retrieval_mode,
            "filters": filters or {},
            "tool_calls": [],
            "trace_id": run_id,
        }

        try:
            if self.graph is not None:
                state = self.graph.invoke(state)  # type: ignore[assignment]
            else:
                state = self._run_sequential(state)

            response = self._state_to_response(state)
            self.trace_logger.add_event(run_id, "run_steps", {"steps": response.run_steps})
            self.trace_logger.add_event(
                run_id,
                "final_assessment",
                {
                    "risk_level": response.assessment.risk_level,
                    "confidence": response.assessment.confidence,
                    "source_count": len(response.sources),
                    "requires_human_review": response.human_review.required,
                },
            )
            self.trace_logger.end_run(
                run_id,
                status="success",
                output={
                    "risk_level": response.assessment.risk_level,
                    "confidence": response.assessment.confidence,
                    "requires_human_review": response.human_review.required,
                    "source_count": len(response.sources),
                },
            )
            return response
        except Exception as exc:
            self.trace_logger.end_run(run_id, status="error", error=str(exc))
            raise

    def _build_graph_or_none(self) -> Optional[Any]:
        try:
            from langgraph.graph import END, START, StateGraph
        except Exception:
            return None

        workflow = StateGraph(GovernanceAgentState)
        workflow.add_node("input_guardrails", self._input_guardrails_node)
        workflow.add_node("classify_ai_system", self._classify_node)
        workflow.add_node("retrieve_evidence", self._retrieve_node)
        workflow.add_node("structured_assessment", self._assessment_node)
        workflow.add_node("output_guardrails", self._output_guardrails_node)
        workflow.add_node("human_review", self._human_review_node)

        workflow.add_edge(START, "input_guardrails")
        workflow.add_edge("input_guardrails", "classify_ai_system")
        workflow.add_edge("classify_ai_system", "retrieve_evidence")
        workflow.add_edge("retrieve_evidence", "structured_assessment")
        workflow.add_edge("structured_assessment", "output_guardrails")
        workflow.add_edge("output_guardrails", "human_review")
        workflow.add_edge("human_review", END)
        return workflow.compile()

    def _run_sequential(self, state: GovernanceAgentState) -> GovernanceAgentState:
        for node in [
            self._input_guardrails_node,
            self._classify_node,
            self._retrieve_node,
            self._assessment_node,
            self._output_guardrails_node,
            self._human_review_node,
        ]:
            state = node(state)
        return state

    def _input_guardrails_node(self, state: GovernanceAgentState) -> GovernanceAgentState:
        text = f"{state.get('question', '')}\n{state.get('system_description', '')}"
        result = self.guardrails.check_input(text)
        state["input_guardrails"] = result
        self.trace_logger.add_event(state["trace_id"], "guardrail_input", result)
        return state

    def _classify_node(self, state: GovernanceAgentState) -> GovernanceAgentState:
        args = ClassifyAiSystemInput(system_description=state["system_description"])
        result = self.tools.classify_ai_system(args)
        state["classification"] = result
        state.setdefault("tool_calls", []).append(
            AgentToolCall(
                name="classify_ai_system",
                arguments=args.model_dump(),
                result_summary=(
                    f"risk_level_hint={result.get('risk_level_hint')}; "
                    f"topics={result.get('governance_topics')}; signals={result.get('signals')}"
                ),
            ).model_dump()
        )
        self.trace_logger.add_event(state["trace_id"], "tool_call", state["tool_calls"][-1])
        return state

    def _retrieve_node(self, state: GovernanceAgentState) -> GovernanceAgentState:
        classification = state.get("classification", {})
        retrieval_query = self._build_retrieval_query(state, classification)
        args = SearchDocumentsInput(
            query=retrieval_query,
            top_k=state.get("top_k", 5),
            candidate_k=state.get("candidate_k", 25),
            retrieval_mode=state.get("retrieval_mode", "hybrid"),
            filters=state.get("filters", {}),
        )
        result = self.tools.search_documents(args)

        # If the agent receives stale/impossible UI filters, do a transparent fallback
        # with relaxed filters. This prevents the Agent Workbench from appearing as if
        # it has no document context when the Qdrant index is actually populated.
        if not result.get("sources") and args.filters:
            relaxed_args = SearchDocumentsInput(
                query=retrieval_query,
                top_k=state.get("top_k", 5),
                candidate_k=state.get("candidate_k", 25),
                retrieval_mode=state.get("retrieval_mode", "hybrid"),
                filters={},
            )
            relaxed_result = self.tools.search_documents(relaxed_args)
            if relaxed_result.get("sources"):
                relaxed_result["applied_filters"] = {}
                relaxed_result["retrieval_strategy"]["filter_fallback"] = "relaxed_filters_after_zero_results"
                result = relaxed_result

        state["retrieval"] = result
        state.setdefault("tool_calls", []).append(
            AgentToolCall(
                name="search_documents",
                arguments=args.model_dump(),
                result_summary=(
                    f"sources={len(result.get('sources', []))}; "
                    f"mode={result.get('retrieval_strategy', {}).get('type')}; "
                    f"fallback={result.get('retrieval_strategy', {}).get('filter_fallback', 'none')}"
                ),
            ).model_dump()
        )
        self.trace_logger.add_event(
            state["trace_id"],
            "tool_call",
            {
                "name": "search_documents",
                "query_preview": retrieval_query[:500],
                "source_count": len(result.get("sources", [])),
                "retrieval_strategy": result.get("retrieval_strategy"),
            },
        )
        return state

    def _build_retrieval_query(self, state: GovernanceAgentState, classification: Dict[str, Any]) -> str:
        description = state.get("system_description", "")
        question = state.get("question", "")
        topics = ", ".join(classification.get("governance_topics") or [])
        signals = ", ".join(classification.get("signals") or [])
        # Broad legal/governance terms help the agent retrieve context even when the
        # user's question is short, e.g. "Is this okay by AI laws?".
        return f"""
User question: {question}
AI system description: {description}
Rule-based risk hint: {classification.get('risk_level_hint')}
Detected signals: {signals}
Detected governance topics: {topics}

Retrieve evidence from AI governance documents for:
- EU AI Act risk classification, prohibited practices, high-risk systems, transparency and deployer/provider obligations;
- GDPR/privacy relevance, personal data, recordings, transcripts, monitoring, lawful basis, transparency and data protection controls;
- NIST AI Risk Management Framework governance, map, measure, manage, trustworthiness and risk controls;
- OECD AI principles, accountability, transparency, human oversight and responsible AI.
""".strip()

    def _assessment_node(self, state: GovernanceAgentState) -> GovernanceAgentState:
        retrieval = state.get("retrieval", {})
        sources = retrieval.get("sources", [])
        source_summary = [
            {
                "label": source.get("label"),
                "title": source.get("title"),
                "source_id": source.get("source_id"),
                "category": source.get("category"),
                "jurisdiction_code": source.get("jurisdiction_code"),
                "year": source.get("year"),
                "preview": source.get("preview"),
            }
            for source in sources
        ]

        user_prompt = f"""
System description:
{state.get('system_description')}

User question:
{state.get('question')}

Rule-based pre-classification:
{state.get('classification')}

Retrieved source summary:
{source_summary}

Retrieved context:
{retrieval.get('context', '')}

Instructions:
- Use the retrieved context and source labels whenever sources are available.
- If sources are available, likely_applicable_documents should include the relevant source titles.
- If sources are available, include at least 2 practical governance obligations unless the context clearly says none apply.
- Each obligation should include source_labels such as ["S1"] or ["S2"].
- Do not provide definitive legal advice.
- If the description is too vague, add missing_information items instead of guessing.

{ASSESSMENT_JSON_INSTRUCTIONS}
""".strip()

        try:
            payload = self.provider.chat_json(
                [
                    ChatMessage(role="system", content=AGENT_SYSTEM_PROMPT),
                    ChatMessage(role="user", content=user_prompt),
                ]
            )
            assessment = AiSystemAssessment.model_validate(payload)
        except Exception as exc:
            assessment = self._fallback_assessment(state, str(exc))

        assessment = self._augment_assessment_with_evidence(assessment, state)
        checklist = self.tools.generate_checklist(GenerateChecklistInput(assessment=assessment.model_dump()))
        state["assessment"] = assessment.model_dump()
        state["checklist"] = checklist
        self.trace_logger.add_event(
            state["trace_id"],
            "structured_assessment",
            {
                "risk_level": assessment.risk_level,
                "confidence": assessment.confidence,
                "obligation_count": len(assessment.obligations),
                "missing_info_count": len(assessment.missing_information),
            },
        )
        return state

    def _augment_assessment_with_evidence(self, assessment: AiSystemAssessment, state: GovernanceAgentState) -> AiSystemAssessment:
        sources = state.get("retrieval", {}).get("sources", [])
        if not sources:
            return assessment

        if not assessment.likely_applicable_documents:
            assessment.likely_applicable_documents = list(dict.fromkeys([s.get("title", "") for s in sources[:4] if s.get("title")]))

        existing_titles = {item.title.lower() for item in assessment.obligations}
        description = state.get("system_description", "").lower()
        all_labels = [s.get("label") for s in sources if s.get("label")]

        def labels_for(*needles: str) -> List[str]:
            labels: List[str] = []
            for source in sources:
                haystack = " ".join(
                    [
                        str(source.get("title") or ""),
                        str(source.get("source_id") or ""),
                        str(source.get("category") or ""),
                        str(source.get("source_type") or ""),
                        " ".join(source.get("topics") or []),
                    ]
                ).lower()
                if any(needle in haystack for needle in needles):
                    labels.append(source.get("label"))
            return [label for label in labels if label] or all_labels[:2]

        def add_obligation(title: str, description_text: str, labels: List[str], confidence: float = 0.72) -> None:
            if title.lower() in existing_titles:
                return
            existing_titles.add(title.lower())
            assessment.obligations.append(
                Obligation(
                    title=title,
                    description=description_text,
                    source_labels=labels[:3],
                    confidence=confidence,
                )
            )

        if any(term in description for term in ["meeting", "record", "recording", "transcript", "audio", "voice", "employee", "customer", "personal data"]):
            add_obligation(
                "Assess privacy and personal-data impacts",
                "Meeting recordings, transcripts or behavioural insights may involve personal data. Identify data categories, lawful basis, transparency notices, retention period, access controls and data-subject rights before deployment.",
                labels_for("gdpr", "privacy", "data"),
            )

        add_obligation(
            "Document intended purpose, users and deployment context",
            "Before implementation, record the intended purpose, affected users, deployment context and whether the system supports or influences decisions. This is needed to assess AI Act, privacy and governance obligations.",
            labels_for("ai_act", "eu ai act", "risk", "nist"),
            confidence=0.68,
        )

        if any(source.get("source_id") == "nist_ai_rmf_1_0" for source in sources):
            add_obligation(
                "Apply AI risk-management controls",
                "Use a risk-management process to govern, map, measure and manage risks, including validity, reliability, safety, security, accountability, transparency, explainability, privacy and fairness considerations.",
                labels_for("nist", "risk management"),
            )

        if any("eu_ai_act" in str(source.get("source_id")) for source in sources):
            add_obligation(
                "Check AI Act category and transparency duties",
                "Confirm whether the system is prohibited, high-risk, limited-risk or lower-risk under the EU AI Act, and document any transparency or human oversight duties that may apply.",
                labels_for("eu_ai_act", "ai act"),
            )

        if not assessment.missing_information:
            assessment.missing_information.append(
                MissingInformation(
                    field="deployment_context",
                    reason="The answer depends on who uses the system, whose data is processed, whether people are monitored or evaluated, and whether outputs influence decisions.",
                )
            )

        if assessment.confidence < 0.55 and sources:
            assessment.confidence = 0.62

        if not assessment.recommended_next_steps:
            assessment.recommended_next_steps = [
                "Create a short AI system card with purpose, users, data categories, outputs and decision impact.",
                "Run a privacy and governance review before production deployment.",
                "Keep human review for outputs that may affect people or compliance decisions.",
            ]

        if not assessment.caveats:
            assessment.caveats = ["This is an informational governance assessment based on indexed sources, not legal advice."]

        return assessment

    def _output_guardrails_node(self, state: GovernanceAgentState) -> GovernanceAgentState:
        answer = self._build_answer_text(state)
        state["answer"] = answer
        sources = state.get("retrieval", {}).get("sources", [])
        output_guardrails = self.guardrails.check_rag_answer(answer, sources)
        grounding = self.groundedness_checker.check(answer, sources)
        state["output_guardrails"] = output_guardrails
        state["grounding"] = grounding
        self.trace_logger.add_event(state["trace_id"], "guardrail_output", output_guardrails)
        self.trace_logger.add_event(state["trace_id"], "groundedness_check", grounding)
        return state

    def _human_review_node(self, state: GovernanceAgentState) -> GovernanceAgentState:
        assessment = state.get("assessment", {})
        guardrail_results = [state.get("input_guardrails", {}), state.get("output_guardrails", {})]
        review = self.guardrails.build_review_decision(
            guardrail_results=guardrail_results,
            confidence=float(assessment.get("confidence", 0.0) or 0.0),
            risk_level=str(assessment.get("risk_level", "unknown")),
        )
        state["human_review"] = review
        self.trace_logger.add_event(state["trace_id"], "human_review_decision", review)
        return state

    def _fallback_assessment(self, state: GovernanceAgentState, error: str) -> AiSystemAssessment:
        classification = state.get("classification", {})
        sources = state.get("retrieval", {}).get("sources", [])
        return AiSystemAssessment(
            system_summary=state.get("system_description", "")[:600],
            risk_level=classification.get("risk_level_hint", "unknown"),
            confidence=0.45,
            likely_applicable_documents=[source.get("title", "") for source in sources[:3]],
            obligations=[],
            missing_information=[
                {"field": "structured_llm_output", "reason": f"Could not parse model JSON: {error}"}
            ],
            recommended_next_steps=["Review retrieved sources manually.", "Re-run with a more specific system description."],
            caveats=["Fallback assessment generated because structured model output could not be parsed."],
        )

    def _build_answer_text(self, state: GovernanceAgentState) -> str:
        assessment = AiSystemAssessment.model_validate(state.get("assessment", {}))
        checklist = state.get("checklist", {}).get("checklist", [])
        source_labels = []
        for source in state.get("retrieval", {}).get("sources", []):
            source_labels.append(f"[{source.get('label')}] {source.get('title')} — {source.get('category')} · {source.get('jurisdiction_code')} · {source.get('year')}")

        obligations = "\n".join(
            f"- {item.title}: {item.description} {' '.join(item.source_labels)}"
            for item in assessment.obligations
        ) or "- No specific obligations could be extracted from the retrieved context."

        missing = "\n".join(
            f"- {item.field}: {item.reason}" for item in assessment.missing_information
        ) or "- None identified from the current description."

        steps = "\n".join(f"- {step}" for step in assessment.recommended_next_steps) or "- Review the evidence and collect missing information."
        checklist_text = "\n".join(f"- {item.get('item')}" for item in checklist[:8]) or "- No checklist items generated."

        return f"""
## AI Governance Assessment

**Summary:** {assessment.system_summary}

**Risk level:** {assessment.risk_level}

**Confidence:** {assessment.confidence:.2f}

**Likely applicable documents:** {', '.join(assessment.likely_applicable_documents) or 'Not enough evidence'}

### Key obligations / governance points
{obligations}

### Missing information
{missing}

### Recommended next steps
{steps}

### Checklist
{checklist_text}

### Sources used
{chr(10).join(source_labels) if source_labels else 'No sources retrieved.'}

This is informational AI governance guidance based on indexed documents, not legal advice.
""".strip()

    def _build_run_steps(self, state: GovernanceAgentState) -> List[Dict[str, Any]]:
        retrieval = state.get("retrieval", {})
        strategy = retrieval.get("retrieval_strategy", {}) or {}
        first_stage = strategy.get("first_stage", {}) or {}
        sources = retrieval.get("sources", []) or []
        assessment = state.get("assessment", {}) or {}
        review = state.get("human_review", {}) or {}
        output_guardrails = state.get("output_guardrails", {}) or {}
        input_guardrails = state.get("input_guardrails", {}) or {}

        return [
            {
                "label": "Input guardrails",
                "status": "warning" if input_guardrails.get("warnings") else "ok",
                "detail": f"{len(input_guardrails.get('warnings', []) or [])} warning(s)",
            },
            {
                "label": "Classify AI system",
                "status": "ok",
                "detail": f"risk hint: {state.get('classification', {}).get('risk_level_hint', 'unknown')}",
            },
            {
                "label": "Search documents tool",
                "status": "ok" if sources else "warning",
                "detail": f"{len(sources)} final source(s); dense={first_stage.get('dense_candidate_count', 'n/a')}; keyword={first_stage.get('keyword_candidate_count', 'n/a')}",
            },
            {
                "label": "Hybrid reranking",
                "status": "ok" if sources else "warning",
                "detail": f"{strategy.get('llm_reranker_status', 'unknown')} · candidates={strategy.get('candidate_count', 'n/a')}",
            },
            {
                "label": "Structured assessment",
                "status": "ok" if assessment.get("obligations") else "warning",
                "detail": f"risk={assessment.get('risk_level', 'unknown')} · obligations={len(assessment.get('obligations', []) or [])}",
            },
            {
                "label": "Output guardrails",
                "status": "warning" if output_guardrails.get("warnings") else "ok",
                "detail": f"{len(output_guardrails.get('warnings', []) or [])} warning(s)",
            },
            {
                "label": "Human review",
                "status": "warning" if review.get("required") else "ok",
                "detail": review.get("status", "n/a"),
            },
        ]

    def _state_to_response(self, state: GovernanceAgentState) -> AgentRunResponse:
        assessment = AiSystemAssessment.model_validate(state.get("assessment", {}))
        review = HumanReviewDecision.model_validate(state.get("human_review", {}))
        return AgentRunResponse(
            answer=state.get("answer", ""),
            assessment=assessment,
            run_steps=self._build_run_steps(state),
            sources=state.get("retrieval", {}).get("sources", []),
            tool_calls=[AgentToolCall.model_validate(item) for item in state.get("tool_calls", [])],
            guardrails={
                "input": state.get("input_guardrails", {}),
                "output": state.get("output_guardrails", {}),
            },
            human_review=review,
            trace_id=state["trace_id"],
            retrieval_strategy=state.get("retrieval", {}).get("retrieval_strategy", {}),
            grounding=state.get("grounding", {}),
        )
