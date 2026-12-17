from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


Role = Literal["system", "user", "assistant"]
RetrievalMode = Literal["vector", "hybrid"]


class ChatMessage(BaseModel):
    role: Role
    content: str = Field(min_length=1)


class ChatRequest(BaseModel):
    messages: List[ChatMessage]


class ChatResponse(BaseModel):
    provider: str
    model: str
    answer: str
    trace_id: Optional[str] = None


class RagFilters(BaseModel):
    source_id: Optional[str] = None
    category: Optional[str] = None
    document_type: Optional[str] = None
    source_type: Optional[str] = None
    jurisdiction_code: Optional[str] = None
    region: Optional[str] = None
    publisher: Optional[str] = None
    language: Optional[str] = None
    legal_status: Optional[str] = None
    topic: Optional[str] = None
    year_from: Optional[int] = None
    year_to: Optional[int] = None

    def cleaned(self) -> Dict[str, Any]:
        data = self.model_dump()
        return {key: value for key, value in data.items() if value not in (None, "", [])}


class RagChatRequest(BaseModel):
    question: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=10)
    candidate_k: int = Field(default=20, ge=1, le=80)
    retrieval_mode: RetrievalMode = "hybrid"
    use_reranker: bool = True
    vector_weight: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    metadata_weight: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    reranker_weight: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    filters: Optional[RagFilters] = None


class RagSource(BaseModel):
    label: str
    title: str
    url: str
    source_id: str
    category: Optional[str] = None
    document_type: Optional[str] = None
    source_type: Optional[str] = None
    jurisdiction: Optional[str] = None
    jurisdiction_code: Optional[str] = None
    region: Optional[str] = None
    publisher: Optional[str] = None
    year: Optional[int] = None
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    language: Optional[str] = None
    legal_status: Optional[str] = None
    topics: List[str] = Field(default_factory=list)
    chunk_index: int
    score: float
    hybrid_score: float = 0.0
    vector_score: float = 0.0
    vector_score_raw: float = 0.0
    keyword_score: float = 0.0
    metadata_score: float = 0.0
    reranker_score: float = 0.0
    metadata_matched_terms: List[str] = Field(default_factory=list)
    retrieval_sources: List[str] = Field(default_factory=list)
    preview: str


class RagChatResponse(BaseModel):
    answer: str
    grounding: Dict[str, Any] = Field(default_factory=dict)
    sources: List[RagSource]
    run_steps: List[Dict[str, Any]] = Field(default_factory=list)
    applied_filters: Dict[str, Any] = Field(default_factory=dict)
    retrieval_strategy: Dict[str, Any] = Field(default_factory=dict)
    guardrails: Dict[str, Any] = Field(default_factory=dict)
    trace_id: Optional[str] = None


class MetadataOption(BaseModel):
    value: str
    label: str


class RagMetadataResponse(BaseModel):
    sources: List[Dict[str, Any]]
    options: Dict[str, List[MetadataOption]]


class AgentAnalyzeRequest(BaseModel):
    system_description: str = Field(min_length=1)
    question: Optional[str] = None
    top_k: int = Field(default=5, ge=1, le=10)
    candidate_k: int = Field(default=25, ge=1, le=80)
    retrieval_mode: RetrievalMode = "hybrid"
    filters: Optional[RagFilters] = None


class ReviewDecisionRequest(BaseModel):
    trace_id: str
    approved: bool
    reviewer: str = "human_reviewer"
    notes: Optional[str] = None


class ReviewDecisionResponse(BaseModel):
    trace_id: str
    status: str
    approved: bool


class DocumentUploadResponse(BaseModel):
    source_id: str
    title: str
    chunks_indexed: int
    metadata: Dict[str, Any]


class TraceSummary(BaseModel):
    run_id: str
    run_type: str
    status: str
    started_at: float
    duration_ms: Optional[int] = None
    event_count: int
    question: str = ""


class ConversationCreateRequest(BaseModel):
    mode: str = "agent"
    title: Optional[str] = None


class ConversationRenameRequest(BaseModel):
    title: str = Field(min_length=1)


class ConversationMessageRequest(BaseModel):
    role: str
    content: str
    mode: Optional[str] = None
    meta: Optional[str] = None
    sources: List[Dict[str, Any]] = Field(default_factory=list)
    applied_filters: Dict[str, Any] = Field(default_factory=dict)
    retrieval_strategy: Optional[Dict[str, Any]] = None
    guardrails: Optional[Dict[str, Any]] = None
    human_review: Optional[Dict[str, Any]] = None
    tool_calls: List[Dict[str, Any]] = Field(default_factory=list)
    run_steps: List[Dict[str, Any]] = Field(default_factory=list)
    trace_id: Optional[str] = None
    is_error: bool = False


class ConversationSummary(BaseModel):
    conversation_id: str
    title: str
    mode: str = "agent"
    created_at: Optional[float] = None
    updated_at: Optional[float] = None
    message_count: int = 0
    last_message_preview: str = ""


class ConversationResponse(BaseModel):
    conversation_id: str
    title: str
    mode: str = "agent"
    created_at: Optional[float] = None
    updated_at: Optional[float] = None
    messages: List[Dict[str, Any]] = Field(default_factory=list)


class EvaluationRunRequest(BaseModel):
    case_ids: List[str] = Field(default_factory=list)
    save: bool = True


class EvaluationCase(BaseModel):
    id: str
    type: str
    question: Optional[str] = None
    system_description: Optional[str] = None
    expected_source_ids: List[str] = Field(default_factory=list)


class EvaluationRunSummary(BaseModel):
    run_id: str
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    duration_ms: Optional[int] = None
    summary: Dict[str, Any] = Field(default_factory=dict)


class ProjectCreateRequest(BaseModel):
    name: str = Field(min_length=1)
    purpose: Optional[str] = None
    description: Optional[str] = None
    owner: Optional[str] = None
    users: Optional[str] = None
    data_categories: Optional[str] = None
    deployment_context: Optional[str] = None
    risk_notes: Optional[str] = None
    status: str = "draft"


class ProjectUpdateRequest(BaseModel):
    name: Optional[str] = None
    purpose: Optional[str] = None
    description: Optional[str] = None
    owner: Optional[str] = None
    users: Optional[str] = None
    data_categories: Optional[str] = None
    deployment_context: Optional[str] = None
    risk_notes: Optional[str] = None
    status: Optional[str] = None


class ProjectAnalyzeRequest(BaseModel):
    question: Optional[str] = None
    top_k: int = Field(default=5, ge=1, le=10)
    candidate_k: int = Field(default=25, ge=1, le=80)
    retrieval_mode: RetrievalMode = "hybrid"
    filters: Optional[RagFilters] = None


class ReviewCreateRequest(BaseModel):
    project_id: Optional[str] = None
    trace_id: Optional[str] = None
    title: str = "AI governance review"
    risk_level: str = "unknown"
    confidence: Optional[float] = None
    reviewer: str = "AI governance / legal / compliance reviewer"
    notes: Optional[str] = None
    payload: Dict[str, Any] = Field(default_factory=dict)


class ReviewTransitionRequest(BaseModel):
    reviewer: str = "human_reviewer"
    notes: Optional[str] = None


class ReportCreateRequest(BaseModel):
    project_id: Optional[str] = None
    trace_id: Optional[str] = None
    title: str = "AI Governance Assessment Report"
    format: Literal["md", "json", "csv"] = "md"
    payload: Dict[str, Any] = Field(default_factory=dict)


class PromptCreateRequest(BaseModel):
    name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    description: Optional[str] = None
    text: str = ""
    status: str = "draft"


class PromptActivateRequest(BaseModel):
    name: str = Field(min_length=1)
    version: str = Field(min_length=1)


class WizardSessionCreateRequest(BaseModel):
    title: Optional[str] = None
    name: str = Field(default="Untitled AI system")
    purpose: Optional[str] = None
    description: Optional[str] = None
    owner: Optional[str] = None
    users: Optional[str] = None
    data_categories: Optional[str] = None
    deployment_context: Optional[str] = None
    risk_notes: Optional[str] = None
    question: Optional[str] = None
    jurisdiction_code: Optional[str] = None
    source_id: Optional[str] = None
    category: Optional[str] = None
    topic: Optional[str] = None
    law_selection_mode: str = "auto"
    law_guidance: Dict[str, Any] = Field(default_factory=dict)
    use_multi_agent_review: bool = False
    top_k: int = Field(default=5, ge=1, le=10)
    candidate_k: int = Field(default=30, ge=1, le=80)
    retrieval_mode: RetrievalMode = "hybrid"
    create_project: bool = True


class WizardSessionUpdateRequest(BaseModel):
    title: Optional[str] = None
    status: Optional[str] = None
    current_step: Optional[str] = None
    profile: Dict[str, Any] = Field(default_factory=dict)
    scope: Dict[str, Any] = Field(default_factory=dict)


class WizardRunRequest(BaseModel):
    question: Optional[str] = None
    top_k: Optional[int] = Field(default=None, ge=1, le=10)
    candidate_k: Optional[int] = Field(default=None, ge=1, le=80)
    retrieval_mode: Optional[RetrievalMode] = None


class WizardReviewRequest(BaseModel):
    reviewer: str = "AI governance / legal / compliance reviewer"
    notes: Optional[str] = None


class WizardReportRequest(BaseModel):
    title: str = "AI Governance Assessment Report"
    format: Literal["md", "json", "csv"] = "md"
