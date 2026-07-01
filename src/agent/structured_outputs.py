from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


RiskLevel = Literal["low", "medium", "high", "prohibited", "unknown"]


class Obligation(BaseModel):
    title: str
    description: str
    source_labels: List[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class MissingInformation(BaseModel):
    field: str
    reason: str


class AiSystemAssessment(BaseModel):
    system_summary: str
    risk_level: RiskLevel
    confidence: float = Field(ge=0.0, le=1.0)
    likely_applicable_documents: List[str] = Field(default_factory=list)
    obligations: List[Obligation] = Field(default_factory=list)
    missing_information: List[MissingInformation] = Field(default_factory=list)
    recommended_next_steps: List[str] = Field(default_factory=list)
    caveats: List[str] = Field(default_factory=list)


class AgentToolCall(BaseModel):
    name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)
    result_summary: str = ""


class HumanReviewDecision(BaseModel):
    required: bool
    reasons: List[str] = Field(default_factory=list)
    recommended_reviewer: Optional[str] = None
    status: str


class AgentRunResponse(BaseModel):
    answer: str
    assessment: AiSystemAssessment
    run_steps: List[Dict[str, Any]] = Field(default_factory=list)
    sources: List[Dict[str, Any]] = Field(default_factory=list)
    tool_calls: List[AgentToolCall] = Field(default_factory=list)
    guardrails: Dict[str, Any] = Field(default_factory=dict)
    human_review: HumanReviewDecision
    trace_id: str
    retrieval_strategy: Dict[str, Any] = Field(default_factory=dict)
    grounding: Dict[str, Any] = Field(default_factory=dict)
