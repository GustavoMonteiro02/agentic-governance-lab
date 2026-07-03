const state = {
  mode: "agent",
  chatHistory: [],
  isLoading: false,
  latestEvalRunId: null,
  sourcesById: {},
  currentConversationId: null,
  conversations: [],
  localMessages: [],
  latestAssistantPayload: null,
};

const messagesEl = document.getElementById("messages");
const composerEl = document.getElementById("composer");
const inputEl = document.getElementById("questionInput");
const sendButton = document.getElementById("sendButton");
const clearButton = document.getElementById("clearButton");
const messageTemplate = document.getElementById("messageTemplate");
const statusDot = document.getElementById("statusDot");
const statusText = document.getElementById("statusText");
const modelText = document.getElementById("modelText");

const conversationSelect = document.getElementById("conversationSelect");
const newConversationButton = document.getElementById("newConversationButton");
const refreshConversationsButton = document.getElementById("refreshConversationsButton");
const deleteConversationButton = document.getElementById("deleteConversationButton");
const conversationStatus = document.getElementById("conversationStatus");

const agentControlsEl = document.getElementById("agentControls");
const ragControlsEl = document.getElementById("ragControls");
const chatControlsEl = document.getElementById("chatControls");
const uploadControlsEl = document.getElementById("uploadControls");
const evalControlsEl = document.getElementById("evalControls");
const projectsControlsEl = document.getElementById("projectsControls");
const reviewsControlsEl = document.getElementById("reviewsControls");
const reportsControlsEl = document.getElementById("reportsControls");
const promptsControlsEl = document.getElementById("promptsControls");
const performanceControlsEl = document.getElementById("performanceControls");
const ingestionControlsEl = document.getElementById("ingestionControls");
const multiAgentControlsEl = document.getElementById("multiAgentControls");
const auditControlsEl = document.getElementById("auditControls");
const opsControlsEl = document.getElementById("opsControls");
const dashboardControlsEl = document.getElementById("dashboardControls");
const evidenceControlsEl = document.getElementById("evidenceControls");
const experimentsControlsEl = document.getElementById("experimentsControls");
const securityControlsEl = document.getElementById("securityControls");
const runEvalsButton = document.getElementById("runEvalsButton");
const refreshEvalsButton = document.getElementById("refreshEvalsButton");
const exportEvalJsonButton = document.getElementById("exportEvalJsonButton");
const exportEvalCsvButton = document.getElementById("exportEvalCsvButton");
const exportEvalMdButton = document.getElementById("exportEvalMdButton");
const clearFiltersButton = document.getElementById("clearFiltersButton");

const createProjectButton = document.getElementById("createProjectButton");
const refreshProjectsButton = document.getElementById("refreshProjectsButton");
const refreshReviewsButton = document.getElementById("refreshReviewsButton");
const createReviewButton = document.getElementById("createReviewButton");
const createReportButton = document.getElementById("createReportButton");
const refreshReportsButton = document.getElementById("refreshReportsButton");
const reportFormatEl = document.getElementById("reportFormat");
const createPromptButton = document.getElementById("createPromptButton");
const refreshPromptsButton = document.getElementById("refreshPromptsButton");
const refreshPerformanceButton = document.getElementById("refreshPerformanceButton");
const refreshIngestionButton = document.getElementById("refreshIngestionButton");
const runMultiAgentButton = document.getElementById("runMultiAgentButton");
const refreshAuditButton = document.getElementById("refreshAuditButton");
const refreshOpsButton = document.getElementById("refreshOpsButton");
const refreshDashboardButton = document.getElementById("refreshDashboardButton");
const loadEvidenceDocsButton = document.getElementById("loadEvidenceDocsButton");
const loadEvidenceChunksButton = document.getElementById("loadEvidenceChunksButton");
const searchEvidenceButton = document.getElementById("searchEvidenceButton");
const evidenceQueryEl = document.getElementById("evidenceQuery");
const evidenceSourceIdEl = document.getElementById("evidenceSourceId");
const runExperimentButton = document.getElementById("runExperimentButton");
const refreshExperimentsButton = document.getElementById("refreshExperimentsButton");
const experimentQuestionEl = document.getElementById("experimentQuestion");
const experimentExpectedSourcesEl = document.getElementById("experimentExpectedSources");
const experimentGenerateAnswersEl = document.getElementById("experimentGenerateAnswers");
const refreshSecurityButton = document.getElementById("refreshSecurityButton");
const redactButton = document.getElementById("redactButton");
const redactInputEl = document.getElementById("redactInput");

const topKEl = document.getElementById("topK");
const candidateKEl = document.getElementById("candidateK");
const retrievalModeEl = document.getElementById("retrievalMode");
const useRerankerEl = document.getElementById("useReranker");
const vectorWeightEl = document.getElementById("vectorWeight");
const metadataWeightEl = document.getElementById("metadataWeight");
const rerankerWeightEl = document.getElementById("rerankerWeight");
const systemPromptEl = document.getElementById("systemPrompt");
const systemDescriptionEl = document.getElementById("systemDescription");
const agentQuestionEl = document.getElementById("agentQuestion");

const filters = {
  source_id: document.getElementById("sourceFilter"),
  category: document.getElementById("categoryFilter"),
  jurisdiction_code: document.getElementById("jurisdictionFilter"),
  source_type: document.getElementById("sourceTypeFilter"),
  topic: document.getElementById("topicFilter"),
  year_from: document.getElementById("yearFromFilter"),
  year_to: document.getElementById("yearToFilter"),
};

function setMode(mode) {
  state.mode = mode;
  document.querySelectorAll(".mode-button").forEach((button) => button.classList.toggle("active", button.dataset.mode === mode));
  agentControlsEl.classList.toggle("hidden", mode !== "agent");
  ragControlsEl.classList.toggle("hidden", mode !== "rag" && mode !== "agent");
  chatControlsEl.classList.toggle("hidden", mode !== "chat");
  uploadControlsEl.classList.toggle("hidden", mode !== "upload");
  evalControlsEl.classList.toggle("hidden", mode !== "evals");
  if (projectsControlsEl) projectsControlsEl.classList.toggle("hidden", mode !== "projects");
  if (reviewsControlsEl) reviewsControlsEl.classList.toggle("hidden", mode !== "reviews");
  if (reportsControlsEl) reportsControlsEl.classList.toggle("hidden", mode !== "reports");
  if (promptsControlsEl) promptsControlsEl.classList.toggle("hidden", mode !== "prompts");
  if (performanceControlsEl) performanceControlsEl.classList.toggle("hidden", mode !== "performance");
  if (ingestionControlsEl) ingestionControlsEl.classList.toggle("hidden", mode !== "ingestion");
  if (multiAgentControlsEl) multiAgentControlsEl.classList.toggle("hidden", mode !== "multiagent");
  if (auditControlsEl) auditControlsEl.classList.toggle("hidden", mode !== "audit");
  if (opsControlsEl) opsControlsEl.classList.toggle("hidden", mode !== "ops");
  if (dashboardControlsEl) dashboardControlsEl.classList.toggle("hidden", mode !== "dashboard");
  if (evidenceControlsEl) evidenceControlsEl.classList.toggle("hidden", mode !== "evidence");
  if (experimentsControlsEl) experimentsControlsEl.classList.toggle("hidden", mode !== "experiments");
  if (securityControlsEl) securityControlsEl.classList.toggle("hidden", mode !== "security");
  composerEl.classList.toggle("hidden", ["upload", "traces", "evals", "projects", "reviews", "reports", "prompts", "performance", "ingestion", "multiagent", "audit", "ops", "dashboard", "evidence", "experiments", "security"].includes(mode));

  if (mode === "agent") inputEl.placeholder = "Optional: ask what you want the agent to analyse. The system description above is the main input.";
  if (mode === "rag") inputEl.placeholder = "Ask something like: What practices are prohibited under the EU AI Act?";
  if (mode === "chat") inputEl.placeholder = "Ask Gemini anything...";

  if (mode === "traces") loadTraces();
  else if (mode === "evals") loadEvaluationDashboard();
  else if (mode === "projects") loadProjects();
  else if (mode === "reviews") loadReviews();
  else if (mode === "reports") loadReports();
  else if (mode === "prompts") loadPrompts();
  else if (mode === "performance") loadPerformance();
  else if (mode === "ingestion") loadIngestionJobs();
  else if (mode === "multiagent") renderEmptyState();
  else if (mode === "audit") loadAuditLog();
  else if (mode === "ops") loadOpsStatus();
  else if (mode === "dashboard") loadDashboard();
  else if (mode === "evidence") loadEvidenceDocuments();
  else if (mode === "experiments") loadExperiments();
  else if (mode === "security") loadSecurityConfig();
  else renderConversationMessages();
}

function renderEmptyState() {
  const contentByMode = {
    agent: {
      title: "Agent Workbench mode",
      text: "The agent runs a multi-step workflow: input guardrails → classify system → call document-search tool → structured assessment → output guardrails → human-review decision.",
      examples: [
        "Describe an AI recruitment screening system above, then ask: Is this high-risk?",
        "Analyze a meeting-recording AI system that creates transcripts and participant insights.",
      ],
    },
    rag: {
      title: "Hybrid RAG mode",
      text: "Qdrant retrieves dense vector candidates and lexical keyword candidates, fuses them, then hybrid reranking chooses the final sources.",
      examples: ["What does the AI Act say about high-risk AI systems?", "How does GDPR relate to AI training data?"],
    },
    chat: {
      title: "Normal chat mode",
      text: "Direct Gemini chat without retrieval, tools, guardrails or sources.",
      examples: ["Explain AI agents simply.", "Give me ideas for an agent portfolio project."],
    },
    upload: {
      title: "Upload mode",
      text: "Upload a PDF/HTML/TXT/MD document, add metadata, and index it directly into Qdrant.",
      examples: ["After upload, return to RAG or Agent mode and filter by source_type=user_upload."],
    },
    projects: {
      title: "Project memory",
      text: "Create persistent AI-system profiles. The agent can analyse the same business object repeatedly instead of treating each chat as isolated.",
      examples: ["Create a Recruitment Screening Assistant profile.", "Click Analyze project to run the agent against the saved profile."],
    },
    reviews: {
      title: "Human review workflow",
      text: "Review items move through pending_review, approved, rejected, needs_changes and finalized states.",
      examples: ["Approve or request changes on high-risk assessments.", "Open the linked trace to audit the agent run."],
    },
    reports: {
      title: "Report generation",
      text: "Generate downloadable governance reports from the latest agent/RAG answer or inspect saved reports.",
      examples: ["Run an agent assessment first.", "Create a Markdown report and download it."],
    },
    prompts: {
      title: "Prompt & policy versioning",
      text: "Track prompt versions used by the system so eval results can be compared after prompt changes.",
      examples: ["Create agent_risk_assessment v2.", "Activate a version and rerun evaluations."],
    },
    performance: {
      title: "Performance dashboard",
      text: "Aggregate traces by run type and inspect latency/cost trade-offs. Streaming endpoints are available in the API.",
      examples: ["Refresh performance after running RAG and Agent queries.", "Open slowest traces to debug latency."],
    },
    evals: {
      title: "Evaluation dashboard",
      text: "Run the project evaluation suite from the UI, inspect pass/fail checks, latency, expected sources and answer previews, then export the run.",
      examples: ["Click Run evaluations.", "Export the latest run as Markdown to include in your portfolio README."],
    },
    ingestion: {
      title: "Background ingestion jobs",
      text: "Inspect document ingestion jobs, progress steps, failures and completed indexing runs.",
      examples: ["Use /documents/upload-job from API docs for async ingestion.", "Refresh jobs after uploading a document."],
    },
    multiagent: {
      title: "Multi-agent review mode",
      text: "Runs specialist agents for AI Act, GDPR, NIST governance and critique, then aggregates the review.",
      examples: ["Describe a recruitment AI system above.", "Run the multi-agent review and compare specialists."],
    },
    audit: {
      title: "Audit log",
      text: "Shows append-only compliance events for important actions like reviews, reports, prompts and ingestion jobs.",
      examples: ["Create a report, then refresh audit.", "Approve a review, then inspect the transition event."],
    },
    ops: {
      title: "Deployment & ops",
      text: "Checks readiness, auth role configuration and operational endpoints for production-style deployment.",
      examples: ["Refresh ops status.", "Use Dockerfile, Makefile and GitHub Actions eval gate."],
    },
    dashboard: {
      title: "Product dashboard",
      text: "A portfolio-friendly executive view that summarizes indexed evidence, projects, reviews, traces, reports and evals.",
      examples: ["Refresh dashboard.", "Use this as the opening screen in demos."],
    },
    evidence: {
      title: "Evidence Explorer",
      text: "Inspect documents and chunks directly in Qdrant to debug retrieval and citations.",
      examples: ["List documents.", "Search evidence for high-risk AI or Article 5."],
    },
    experiments: {
      title: "Experiment Lab",
      text: "Compare retrieval strategies and show why your RAG settings are chosen based on quality, not guesswork.",
      examples: ["Run hybrid+reranker vs vector-only.", "Compare source hits and groundedness."],
    },
    security: {
      title: "Security & secrets",
      text: "Check env/config readiness and validate that traces/config outputs do not leak secrets.",
      examples: ["Check safe config.", "Test redaction with a fake API key."],
    },
  };
  const item = contentByMode[state.mode] || contentByMode.agent;
  messagesEl.innerHTML = `
    <div class="empty-state">
      <strong>${escapeHtml(item.title)}</strong>
      <p>${escapeHtml(item.text)}</p>
      <p><strong>Try:</strong></p>
      <ul>${item.examples.map((example) => `<li>${escapeHtml(example)}</li>`).join("")}</ul>
    </div>`;
}

function clearMessages() {
  if (state.mode === "traces") return loadTraces();
  if (state.mode === "evals") return loadEvaluationDashboard();
  if (state.mode === "projects") return loadProjects();
  if (state.mode === "reviews") return loadReviews();
  if (state.mode === "reports") return loadReports();
  if (state.mode === "prompts") return loadPrompts();
  if (state.mode === "performance") return loadPerformance();
  if (state.mode === "ingestion") return loadIngestionJobs();
  if (state.mode === "multiagent") return renderEmptyState();
  if (state.mode === "audit") return loadAuditLog();
  if (state.mode === "ops") return loadOpsStatus();
  if (state.mode === "dashboard") return loadDashboard();
  if (state.mode === "evidence") return loadEvidenceDocuments();
  if (state.mode === "experiments") return loadExperiments();
  if (state.mode === "security") return loadSecurityConfig();
  messagesEl.innerHTML = "";
  renderEmptyState();
}

function renderConversationMessages() {
  messagesEl.innerHTML = "";
  const visible = state.localMessages.filter((msg) => ["agent", "rag", "chat", "upload"].includes(msg.mode || msg.meta || state.mode));
  if (!visible.length) {
    renderEmptyState();
    return;
  }
  visible.forEach((msg) => appendMessage({ ...msg, persist: false }));
}

async function initConversations() {
  await loadConversations();
  if (!state.conversations.length) {
    await createConversation("agent");
  } else {
    await loadConversation(state.conversations[0].conversation_id);
  }
}

async function loadConversations(selectedId = null) {
  try {
    const response = await fetch("/conversations?limit=50");
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
    state.conversations = data;
    conversationSelect.innerHTML = data.map((item) => `<option value="${escapeHtml(item.conversation_id)}">${escapeHtml(item.title)} · ${escapeHtml(String(item.message_count))} msg</option>`).join("");
    if (selectedId) conversationSelect.value = selectedId;
    else if (state.currentConversationId) conversationSelect.value = state.currentConversationId;
    conversationStatus.textContent = data.length ? `${data.length} saved chat(s). Messages are stored in data/chats.` : "No saved chats yet.";
  } catch (error) {
    conversationStatus.textContent = `Could not load chats: ${error.message}`;
  }
}

async function createConversation(mode = state.mode) {
  const response = await fetch("/conversations", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ mode, title: `New ${mode} conversation` }),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  state.currentConversationId = data.conversation_id;
  state.localMessages = [];
  state.chatHistory = [];
  await loadConversations(data.conversation_id);
  renderConversationMessages();
}

async function loadConversation(conversationId) {
  if (!conversationId) return;
  const response = await fetch(`/conversations/${encodeURIComponent(conversationId)}`);
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  state.currentConversationId = data.conversation_id;
  state.localMessages = data.messages || [];
  state.chatHistory = rebuildNormalChatHistory(state.localMessages);
  conversationSelect.value = data.conversation_id;
  conversationStatus.textContent = `Loaded: ${data.title} · ${state.localMessages.length} message(s)`;
  if (state.mode === "traces") loadTraces();
  else if (state.mode === "evals") loadEvaluationDashboard();
  else renderConversationMessages();
}

function rebuildNormalChatHistory(messages) {
  const chatMessages = [];
  for (const msg of messages || []) {
    if ((msg.mode || msg.meta) === "chat" && ["user", "assistant"].includes(msg.role)) {
      chatMessages.push({ role: msg.role, content: msg.content });
    }
  }
  return chatMessages;
}

async function persistMessage(message) {
  if (!state.currentConversationId) return;
  try {
    await fetch(`/conversations/${encodeURIComponent(state.currentConversationId)}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(message),
    });
    await loadConversations(state.currentConversationId);
  } catch (error) {
    conversationStatus.textContent = `Message not saved: ${error.message}`;
  }
}

function appendMessage({ role, content, meta = "", mode = null, sources = [], appliedFilters = {}, retrievalStrategy = null, guardrails = null, humanReview = null, toolCalls = [], runSteps = [], traceId = null, isError = false, persist = true }) {
  const emptyState = messagesEl.querySelector(".empty-state");
  if (emptyState) emptyState.remove();
  const node = messageTemplate.content.firstElementChild.cloneNode(true);
  node.classList.add(role === "user" ? "user" : "assistant");
  if (isError) node.classList.add("error");
  node.querySelector(".message-role").textContent = role === "user" ? "You" : "Assistant";
  node.querySelector(".message-meta").textContent = meta || mode || "";
  node.querySelector(".message-content").innerHTML = renderMarkdown(content);

  const detailsEl = node.querySelector(".applied-filters");
  const detailParts = [];
  if (traceId) detailParts.push(`<strong>Trace</strong><div class="filter-tags"><span>${escapeHtml(traceId)}</span><button class="tiny trace-open-inline" data-trace-id="${escapeHtml(traceId)}" type="button">Open trace</button></div>`);
  if (runSteps && runSteps.length) detailParts.push(renderRunSteps(runSteps));
  if (retrievalStrategy) detailParts.push(renderStrategy(retrievalStrategy));
  if (guardrails) detailParts.push(renderGuardrails(guardrails));
  if (humanReview) detailParts.push(renderHumanReview(humanReview));
  if (arguments[0].grounding) detailParts.push(renderGrounding(arguments[0].grounding));
  if (toolCalls.length) detailParts.push(renderToolCalls(toolCalls));
  const activeFilters = Object.entries(appliedFilters || {}).filter(([, value]) => value !== null && value !== "");
  if (activeFilters.length) {
    detailParts.push(`<strong>Applied filters</strong><div class="filter-tags">${activeFilters.map(([key, value]) => `<span>${escapeHtml(key)}: ${escapeHtml(String(value))}</span>`).join("")}</div>`);
  }
  if (detailParts.length) detailsEl.innerHTML = detailParts.join("");
  else detailsEl.remove();

  const sourcesEl = node.querySelector(".sources");
  if (!sources.length) sourcesEl.remove();
  else sourcesEl.innerHTML = sources.map(renderSourceCard).join("");

  messagesEl.appendChild(node);
  messagesEl.scrollTop = messagesEl.scrollHeight;

  const savedMessage = { role, content, meta, mode: mode || meta || state.mode, sources, applied_filters: appliedFilters, retrieval_strategy: retrievalStrategy, guardrails, human_review: humanReview, tool_calls: toolCalls, run_steps: runSteps, trace_id: traceId, grounding: arguments[0].grounding || null, assessment: arguments[0].assessment || null, is_error: isError };
  if (role === "assistant" && !isError) state.latestAssistantPayload = savedMessage;
  if (persist) {
    state.localMessages.push(savedMessage);
    persistMessage(savedMessage);
  }
}

function renderRunSteps(steps) {
  return `
    <strong>Execution flow</strong>
    <div class="step-flow">
      ${steps.map((step, index) => `
        <div class="step-card ${escapeHtml(step.status || "ok")}">
          <div class="step-index">${index + 1}</div>
          <div>
            <strong>${escapeHtml(step.label || "Step")}</strong>
            <small>${escapeHtml(step.detail || "")}</small>
          </div>
        </div>`).join("")}
    </div>`;
}

function renderMarkdown(content) {
  const escaped = escapeHtml(content || "");
  return escaped
    .replace(/^### (.*)$/gm, "<h3>$1</h3>")
    .replace(/^## (.*)$/gm, "<h2>$1</h2>")
    .replace(/^# (.*)$/gm, "<h1>$1</h1>")
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/^- (.*)$/gm, '<div class="bullet-line">• $1</div>')
    .replace(/\n/g, "<br />");
}

function showProcessingSteps(mode) {
  const emptyState = messagesEl.querySelector(".empty-state");
  if (emptyState) emptyState.remove();
  const steps = mode === "agent"
    ? ["Input guardrails", "Classify system", "Search documents", "Build structured assessment", "Guardrails + human review"]
    : mode === "rag"
      ? ["Embed query", "Dense + keyword search", "Fusion", "Rerank", "Generate grounded answer"]
      : ["Call Gemini", "Generate answer"];
  const node = document.createElement("article");
  node.className = "message assistant processing-card";
  node.innerHTML = `
    <div class="message-header"><strong class="message-role">Assistant</strong><small>working...</small></div>
    <div class="processing-title">Showing the pipeline while the request runs</div>
    <div class="step-flow">
      ${steps.map((step, index) => `
        <div class="step-card pending">
          <div class="step-index">${index + 1}</div>
          <div><strong>${escapeHtml(step)}</strong><small>pending / running</small></div>
        </div>`).join("")}
    </div>`;
  messagesEl.appendChild(node);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return node;
}

function renderStrategy(strategy) {
  const weights = strategy.weights || {};
  const first = strategy.first_stage || {};
  return `
    <strong>Retrieval strategy</strong>
    <div class="filter-tags">
      <span>${escapeHtml(strategy.type || "unknown")}</span>
      <span>mode: ${escapeHtml(first.mode || "n/a")}</span>
      <span>dense: ${escapeHtml(String(first.dense_candidate_count ?? "n/a"))}</span>
      <span>keyword: ${escapeHtml(String(first.keyword_candidate_count ?? "n/a"))}</span>
      <span>candidates: ${escapeHtml(String(strategy.candidate_count ?? "n/a"))}</span>
      <span>reranker: ${escapeHtml(strategy.llm_reranker_status || "n/a")}</span>
      <span>w: v=${escapeHtml(String(weights.vector ?? "n/a"))}, m=${escapeHtml(String(weights.metadata ?? "n/a"))}, r=${escapeHtml(String(weights.reranker ?? "n/a"))}</span>
    </div>`;
}

function renderGuardrails(guardrails) {
  const warnings = [...((guardrails.input || {}).warnings || []), ...((guardrails.output || {}).warnings || [])];
  if (!warnings.length) return `<strong>Guardrails</strong><div class="filter-tags"><span>Passed</span></div>`;
  return `<strong>Guardrails</strong><div class="filter-tags">${warnings.map((warning) => `<span>${escapeHtml(warning)}</span>`).join("")}</div>`;
}

function renderHumanReview(review) {
  const reasons = review.reasons || [];
  return `<strong>Human-in-the-loop</strong><div class="filter-tags"><span>${review.required ? "Required" : "Not required"}</span><span>${escapeHtml(review.status || "n/a")}</span>${reasons.map((reason) => `<span>${escapeHtml(reason)}</span>`).join("")}</div>`;
}

function renderGrounding(grounding) {
  const warnings = grounding.warnings || [];
  const claims = (grounding.claim_verifications || []).slice(0, 8);
  const claimRows = claims.length ? `<details class="grounding-details"><summary>Claim-level verification</summary>${claims.map((claim) => `<div class="claim-row ${escapeHtml(claim.status || "")}"><strong>${escapeHtml(claim.status || "unknown")}</strong><p>${escapeHtml(claim.claim || "")}</p><small>citations: ${escapeHtml((claim.citations || []).join(", ") || "none")} · overlap: ${escapeHtml(String(claim.best_overlap ?? "n/a"))}</small></div>`).join("")}</details>` : "";
  return `<strong>Groundedness</strong><div class="filter-tags"><span>support: ${escapeHtml(String(grounding.support_score ?? "n/a"))}</span><span>supported claims: ${escapeHtml(String(grounding.supported_claims ?? "n/a"))}/${escapeHtml(String(grounding.total_claims ?? "n/a"))}</span><span>${escapeHtml(grounding.status || "n/a")}</span>${warnings.map((warning) => `<span>${escapeHtml(warning)}</span>`).join("")}</div>${claimRows}`;
}

function renderToolCalls(toolCalls) {
  return `<strong>Tool calls</strong><div class="tool-call-list">${toolCalls.map((tool) => `<details><summary>${escapeHtml(tool.name)}</summary><pre>${escapeHtml(JSON.stringify(tool, null, 2))}</pre></details>`).join("")}</div>`;
}

function renderSourceCard(source) {
  const topics = Array.isArray(source.topics) ? source.topics.join(", ") : "";
  const retrievalSources = Array.isArray(source.retrieval_sources) ? source.retrieval_sources.join(", ") : "";
  return `
    <article class="source-card">
      <div class="source-title">[${escapeHtml(source.label)}] ${escapeHtml(source.title)}</div>
      <div class="source-meta"><strong>Citation:</strong> ${escapeHtml(source.citation || "n/a")}</div>
      <div class="source-meta">${escapeHtml(source.category || "n/a")} · ${escapeHtml(source.jurisdiction_code || "n/a")} · ${escapeHtml(String(source.year || "n/a"))} · pages ${escapeHtml(formatPages(source))} · chunk ${escapeHtml(String(source.chunk_index))}</div>
      <div class="score-grid">
        <span>Hybrid <strong>${escapeHtml(formatScore(source.hybrid_score))}</strong></span>
        <span>Vector <strong>${escapeHtml(formatScore(source.vector_score))}</strong></span>
        <span>Keyword <strong>${escapeHtml(formatScore(source.keyword_score))}</strong></span>
        <span>Metadata <strong>${escapeHtml(formatScore(source.metadata_score))}</strong></span>
        <span>Reranker <strong>${escapeHtml(formatScore(source.reranker_score))}</strong></span>
      </div>
      <div class="source-meta">${escapeHtml(source.source_type || "")} · ${escapeHtml(topics)} · retrieved by: ${escapeHtml(retrievalSources)}</div>
      <p>${escapeHtml(source.preview || "")}</p>
    </article>`;
}

function formatScore(value) { return Number(value || 0).toFixed(4); }
function formatPages(source) { if (!source.page_start && !source.page_end) return "n/a"; if (source.page_start === source.page_end) return String(source.page_start); return `${source.page_start || "?"}-${source.page_end || "?"}`; }
function escapeHtml(value) { return String(value).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;").replaceAll("'", "&#039;"); }
function setLoading(isLoading) { state.isLoading = isLoading; sendButton.disabled = isLoading; sendButton.textContent = isLoading ? "Sending..." : "Send"; }

async function checkHealth() {
  try {
    const response = await fetch("/health");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    statusDot.classList.add("ok");
    statusText.textContent = `API online · ${data.provider}`;
    const ragResponse = await fetch("/rag/stats");
    if (ragResponse.ok) {
      const ragData = await ragResponse.json();
      modelText.textContent = `${data.model} · Qdrant: ${ragData.chunks} chunks`;
    } else modelText.textContent = data.model;
  } catch (error) {
    statusDot.classList.add("error");
    statusText.textContent = "API offline";
    modelText.textContent = error.message;
  }
}

async function loadMetadataOptions() {
  try {
    const response = await fetch("/rag/metadata");
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
    state.sourcesById = Object.fromEntries((data.sources || []).map((source) => [source.id, source]));
    fillSelect(filters.source_id, data.options.source_id, "All documents");
    fillSelect(filters.category, data.options.category, "All categories");
    fillSelect(filters.jurisdiction_code, data.options.jurisdiction_code, "All jurisdictions");
    fillSelect(filters.source_type, data.options.source_type, "All source types");
    fillSelect(filters.topic, data.options.topic, "All topics");
  } catch (error) { console.error(error); }
}

function fillSelect(selectEl, options = [], placeholder = "All") { selectEl.innerHTML = `<option value="">${escapeHtml(placeholder)}</option>` + options.map((option) => `<option value="${escapeHtml(option.value)}">${escapeHtml(option.label)}</option>`).join(""); }

function clearMetadataFiltersExceptSource() {
  filters.category.value = "";
  filters.jurisdiction_code.value = "";
  filters.source_type.value = "";
  filters.topic.value = "";
  filters.year_from.value = "";
  filters.year_to.value = "";
}

function clearAllFilters() {
  for (const element of Object.values(filters)) element.value = "";
}

function buildFiltersPayload() {
  const payload = {};
  const selectedSource = filters.source_id.value.trim();
  if (selectedSource) {
    payload.source_id = selectedSource;
    return payload;
  }
  for (const [key, element] of Object.entries(filters)) {
    if (key === "source_id") continue;
    const rawValue = element.value.trim();
    if (!rawValue) continue;
    payload[key] = key.startsWith("year_") ? Number(rawValue) : rawValue;
  }
  return payload;
}

function commonRagPayload(question) {
  const filterPayload = buildFiltersPayload();
  return {
    question,
    top_k: Number(topKEl.value),
    candidate_k: Number(candidateKEl.value),
    retrieval_mode: retrievalModeEl.value,
    use_reranker: useRerankerEl.checked,
    vector_weight: Number(vectorWeightEl.value),
    metadata_weight: Number(metadataWeightEl.value),
    reranker_weight: Number(rerankerWeightEl.value),
    filters: Object.keys(filterPayload).length > 0 ? filterPayload : null,
  };
}

async function sendRagQuestion(question) {
  const response = await fetch("/rag/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(commonRagPayload(question)) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  appendMessage({ role: "assistant", content: data.answer, meta: `${data.sources.length} source(s)`, mode: "rag", sources: data.sources, appliedFilters: data.applied_filters, retrievalStrategy: data.retrieval_strategy, guardrails: data.guardrails, runSteps: data.run_steps, traceId: data.trace_id, grounding: data.grounding, assessment: data.assessment });
}

async function sendAgentAnalysis(question) {
  const systemDescription = systemDescriptionEl.value.trim() || question;
  const filterPayload = buildFiltersPayload();
  const body = { system_description: systemDescription, question: agentQuestionEl.value.trim() || question, top_k: Number(topKEl.value), candidate_k: Number(candidateKEl.value), retrieval_mode: retrievalModeEl.value, filters: Object.keys(filterPayload).length > 0 ? filterPayload : null };
  const response = await fetch("/agent/analyze", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  appendMessage({ role: "assistant", content: data.answer, meta: `risk: ${data.assessment.risk_level} · confidence: ${data.assessment.confidence}`, mode: "agent", sources: data.sources, retrievalStrategy: data.retrieval_strategy, guardrails: data.guardrails, humanReview: data.human_review, toolCalls: data.tool_calls, runSteps: data.run_steps, traceId: data.trace_id, grounding: data.grounding, assessment: data.assessment });
}

async function sendNormalChat(question) {
  if (state.chatHistory.length === 0) state.chatHistory.push({ role: "system", content: systemPromptEl.value });
  state.chatHistory.push({ role: "user", content: question });
  const response = await fetch("/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ messages: state.chatHistory }) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  state.chatHistory.push({ role: "assistant", content: data.answer });
  appendMessage({ role: "assistant", content: data.answer, meta: `${data.provider} · ${data.model}`, mode: "chat", traceId: data.trace_id });
}

function updateEvalExportButtons(runId) {
  state.latestEvalRunId = runId || null;
  [exportEvalJsonButton, exportEvalCsvButton, exportEvalMdButton].forEach((button) => { if (button) button.disabled = !state.latestEvalRunId; });
}

function formatPercent(value) {
  if (value === undefined || value === null) return "0%";
  return `${(Number(value) * 100).toFixed(1)}%`;
}

function renderEvalRun(run) {
  const summary = run.summary || {};
  const resultClass = Number(summary.failed || 0) === 0 ? "ok" : "warning";
  return `
    <article class="message assistant eval-run-card">
      <div class="message-header"><strong>Eval run ${escapeHtml(run.run_id)}</strong><small>${escapeHtml(String(run.duration_ms || 0))}ms</small></div>
      <div class="metric-grid">
        <span class="metric ${resultClass}"><strong>${escapeHtml(String(summary.passed || 0))}/${escapeHtml(String(summary.total || 0))}</strong><small>passed</small></span>
        <span class="metric"><strong>${escapeHtml(formatPercent(summary.pass_rate))}</strong><small>pass rate</small></span>
        <span class="metric"><strong>${escapeHtml(String(summary.avg_latency_ms || 0))}ms</strong><small>avg latency</small></span>
      </div>
      <div class="eval-actions">
        <button class="secondary view-eval-button" data-run-id="${escapeHtml(run.run_id)}" type="button">Open details</button>
        <button class="secondary export-eval-button" data-run-id="${escapeHtml(run.run_id)}" data-format="json" type="button">JSON</button>
        <button class="secondary export-eval-button" data-run-id="${escapeHtml(run.run_id)}" data-format="csv" type="button">CSV</button>
        <button class="secondary export-eval-button" data-run-id="${escapeHtml(run.run_id)}" data-format="md" type="button">Markdown</button>
      </div>
    </article>`;
}

function renderEvalDetail(run) {
  updateEvalExportButtons(run.run_id);
  const summary = run.summary || {};
  messagesEl.innerHTML = `
    <div class="eval-detail">
      <div class="eval-header"><h2>Evaluation run</h2><span>${escapeHtml(run.run_id)}</span></div>
      <div class="metric-grid">
        <span class="metric ${Number(summary.failed || 0) === 0 ? "ok" : "warning"}"><strong>${escapeHtml(String(summary.passed || 0))}/${escapeHtml(String(summary.total || 0))}</strong><small>passed</small></span>
        <span class="metric"><strong>${escapeHtml(formatPercent(summary.pass_rate))}</strong><small>pass rate</small></span>
        <span class="metric"><strong>${escapeHtml(String(summary.avg_latency_ms || 0))}ms</strong><small>avg latency</small></span>
        <span class="metric"><strong>${escapeHtml(String(run.duration_ms || 0))}ms</strong><small>total duration</small></span>
      </div>
    </div>
    <div class="eval-table-wrap">
      <table class="eval-table">
        <thead><tr><th>Case</th><th>Type</th><th>Result</th><th>Latency</th><th>Checks</th><th>Sources</th></tr></thead>
        <tbody>${(run.results || []).map(renderEvalCaseRow).join("")}</tbody>
      </table>
    </div>`;
}

function renderEvalCaseRow(item) {
  const checks = Object.entries(item.checks || {}).map(([key, value]) => `<span class="check-pill ${value ? "ok" : "fail"}">${escapeHtml(key)}: ${escapeHtml(String(value))}</span>`).join(" ");
  const sources = (item.source_ids || []).filter(Boolean).map((source) => `<span>${escapeHtml(source)}</span>`).join(" ");
  const error = item.error ? `<div class="eval-error">${escapeHtml(item.error)}</div>` : "";
  const preview = item.answer_preview ? `<details><summary>Answer preview</summary><p>${escapeHtml(item.answer_preview)}</p></details>` : "";
  return `
    <tr>
      <td><strong>${escapeHtml(item.id)}</strong>${error}${preview}</td>
      <td>${escapeHtml(item.type)}</td>
      <td><span class="result-pill ${item.passed ? "pass" : "fail"}">${item.passed ? "PASS" : "FAIL"}</span></td>
      <td>${escapeHtml(String(item.latency_ms || 0))}ms</td>
      <td>${checks || "n/a"}</td>
      <td><div class="source-tags">${sources || "n/a"}</div></td>
    </tr>`;
}

async function loadEvaluationDashboard() {
  messagesEl.innerHTML = `<div class="empty-state"><strong>Loading evaluation runs...</strong></div>`;
  try {
    const response = await fetch("/evals/results?limit=20");
    const runs = await response.json();
    if (!response.ok) throw new Error(runs.detail || `HTTP ${response.status}`);
    if (runs.length) updateEvalExportButtons(runs[0].run_id);
    messagesEl.innerHTML = runs.length ? `
      <div class="empty-state"><strong>Evaluation history</strong><p>Run the suite again or open a previous run. Exports use the selected/latest run.</p></div>
      ${runs.map(renderEvalRun).join("")}` : `<div class="empty-state"><strong>No evaluation runs yet.</strong><p>Click Run evaluations to execute evals/questions.json.</p></div>`;
    bindEvalListButtons();
  } catch (error) {
    messagesEl.innerHTML = `<div class="empty-state"><strong>Error loading evaluations</strong><p>${escapeHtml(error.message)}</p></div>`;
  }
}

function bindEvalListButtons() {
  document.querySelectorAll(".view-eval-button").forEach((button) => button.addEventListener("click", () => loadEvaluationRun(button.dataset.runId)));
  document.querySelectorAll(".export-eval-button").forEach((button) => button.addEventListener("click", () => downloadEvaluation(button.dataset.runId, button.dataset.format)));
}

async function loadEvaluationRun(runId) {
  messagesEl.innerHTML = `<div class="empty-state"><strong>Loading evaluation run...</strong></div>`;
  try {
    const response = await fetch(`/evals/results/${encodeURIComponent(runId)}`);
    const run = await response.json();
    if (!response.ok) throw new Error(run.detail || `HTTP ${response.status}`);
    renderEvalDetail(run);
  } catch (error) {
    messagesEl.innerHTML = `<div class="empty-state"><strong>Error loading evaluation run</strong><p>${escapeHtml(error.message)}</p></div>`;
  }
}

async function runEvaluations() {
  runEvalsButton.disabled = true;
  runEvalsButton.textContent = "Running...";
  messagesEl.innerHTML = `<div class="empty-state"><strong>Running evaluations...</strong><p>This calls Gemini and Qdrant, so it may take a little while.</p></div>`;
  try {
    const response = await fetch("/evals/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ case_ids: [], save: true }) });
    const run = await response.json();
    if (!response.ok) throw new Error(run.detail || `HTTP ${response.status}`);
    renderEvalDetail(run);
  } catch (error) {
    messagesEl.innerHTML = `<div class="empty-state"><strong>Evaluation error</strong><p>${escapeHtml(error.message)}</p></div>`;
  } finally {
    runEvalsButton.disabled = false;
    runEvalsButton.textContent = "Run evaluations";
  }
}

function downloadEvaluation(runId, format) {
  if (!runId) return;
  window.location.href = `/evals/results/${encodeURIComponent(runId)}/export?format=${encodeURIComponent(format)}`;
}

async function loadTraces() {
  messagesEl.innerHTML = `<div class="empty-state"><strong>Loading traces...</strong></div>`;
  try {
    const response = await fetch("/traces?limit=30");
    const traces = await response.json();
    if (!response.ok) throw new Error(traces.detail || `HTTP ${response.status}`);
    messagesEl.innerHTML = traces.length ? `
      <div class="trace-dashboard-header">
        <h2>Trace dashboard</h2>
        <p>Each card is one backend run. Open a trace to see the timeline, inputs, retrieval metrics, guardrails and final output.</p>
      </div>
      <div class="trace-grid">${traces.map(renderTraceCard).join("")}</div>` : `<div class="empty-state"><strong>No traces yet.</strong><p>Run a RAG or Agent query first.</p></div>`;
    bindTraceButtons();
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Error loading traces</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

function renderTraceCard(trace) {
  const metrics = trace.key_metrics || {};
  const metricTags = Object.entries(metrics).map(([key, value]) => `<span>${escapeHtml(key)}: ${escapeHtml(String(value))}</span>`).join("");
  return `
    <article class="trace-card ${escapeHtml(trace.status || "")}">
      <div class="trace-card-head">
        <strong>${escapeHtml(trace.type_label || trace.run_type)}</strong>
        <span>${escapeHtml(trace.status || "unknown")}</span>
      </div>
      <p>${escapeHtml(trace.input_preview || "No input preview")}</p>
      <div class="filter-tags">
        <span>${escapeHtml(String(trace.duration_ms || "running"))}ms</span>
        <span>${escapeHtml(String(trace.event_count || 0))} event(s)</span>
        ${metricTags}
      </div>
      <small>${escapeHtml(trace.started_at_iso || "")}</small>
      <button class="secondary open-trace-button" data-run-id="${escapeHtml(trace.run_id)}" type="button">Open readable trace</button>
    </article>`;
}

function bindTraceButtons() {
  document.querySelectorAll(".open-trace-button").forEach((button) => button.addEventListener("click", () => loadTraceView(button.dataset.runId)));
}

async function loadTraceView(runId) {
  messagesEl.innerHTML = `<div class="empty-state"><strong>Loading trace...</strong></div>`;
  try {
    const response = await fetch(`/traces/${encodeURIComponent(runId)}/view`);
    const trace = await response.json();
    if (!response.ok) throw new Error(trace.detail || `HTTP ${response.status}`);
    renderTraceView(trace);
  } catch (error) {
    messagesEl.innerHTML = `<div class="empty-state"><strong>Error loading trace</strong><p>${escapeHtml(error.message)}</p></div>`;
  }
}

function renderTraceView(trace) {
  const metrics = trace.key_metrics || {};
  const metricTags = Object.entries(metrics).map(([key, value]) => `<span>${escapeHtml(key)}: ${escapeHtml(String(value))}</span>`).join("");
  messagesEl.innerHTML = `
    <div class="trace-detail">
      <button class="secondary" id="backToTracesButton" type="button">← Back to traces</button>
      <div class="trace-detail-head">
        <div><h2>${escapeHtml(trace.type_label || trace.run_type)}</h2><p>${escapeHtml(trace.input_preview || "No input preview")}</p></div>
        <div class="trace-status ${escapeHtml(trace.status || "")}">${escapeHtml(trace.status || "unknown")}</div>
      </div>
      <div class="metric-grid">
        <span class="metric"><strong>${escapeHtml(String(trace.duration_ms || "running"))}</strong><small>duration ms</small></span>
        <span class="metric"><strong>${escapeHtml(String(trace.raw_event_count || trace.event_count || 0))}</strong><small>events</small></span>
        <span class="metric"><strong>${escapeHtml(trace.started_at_iso || "n/a")}</strong><small>started</small></span>
      </div>
      <div class="filter-tags">${metricTags}</div>
      ${trace.error ? `<div class="eval-error">${escapeHtml(trace.error)}</div>` : ""}
      <h3>Timeline</h3>
      <div class="trace-timeline">${(trace.timeline || []).map(renderTraceStep).join("")}</div>
      <details class="trace-json"><summary>Inputs</summary><pre>${escapeHtml(JSON.stringify(trace.inputs || {}, null, 2))}</pre></details>
      <details class="trace-json"><summary>Output</summary><pre>${escapeHtml(JSON.stringify(trace.output || {}, null, 2))}</pre></details>
    </div>`;
  document.getElementById("backToTracesButton").addEventListener("click", loadTraces);
}

function renderTraceStep(step) {
  return `
    <div class="trace-step ${escapeHtml(step.status || "ok")}">
      <div class="trace-step-index">${escapeHtml(String(step.index))}</div>
      <div class="trace-step-body">
        <strong>${escapeHtml(step.label || step.name)}</strong>
        <small>${escapeHtml(step.timestamp_iso || "")}</small>
        <p>${escapeHtml(step.details || "")}</p>
        <details><summary>Payload</summary><pre>${escapeHtml(JSON.stringify(step.payload || {}, null, 2))}</pre></details>
      </div>
    </div>`;
}



async function loadProjects() {
  messagesEl.innerHTML = `<div class="empty-state"><strong>Loading projects...</strong></div>`;
  try {
    const response = await fetch("/projects?limit=100");
    const projects = await response.json();
    if (!response.ok) throw new Error(projects.detail || `HTTP ${response.status}`);
    messagesEl.innerHTML = projects.length ? `
      <div class="empty-state"><strong>Project memory</strong><p>Saved AI-system profiles turn the app from chat into agentic case management.</p></div>
      <div class="trace-grid">${projects.map(renderProjectCard).join("")}</div>` : `<div class="empty-state"><strong>No projects yet.</strong><p>Create an AI-system profile above.</p></div>`;
    bindProjectButtons();
  } catch (error) {
    messagesEl.innerHTML = `<div class="empty-state"><strong>Error loading projects</strong><p>${escapeHtml(error.message)}</p></div>`;
  }
}

function renderProjectCard(project) {
  return `
    <article class="trace-card">
      <div class="trace-card-head"><strong>${escapeHtml(project.name || "Untitled")}</strong><span>${escapeHtml(project.status || "draft")}</span></div>
      <p>${escapeHtml(project.preview || "No description")}</p>
      <div class="filter-tags"><span>${escapeHtml(String(project.assessment_count || 0))} assessment(s)</span><span>${escapeHtml(String(project.review_count || 0))} review(s)</span><span>${escapeHtml(String(project.report_count || 0))} report(s)</span></div>
      <button class="secondary analyze-project-button" data-project-id="${escapeHtml(project.project_id)}" type="button">Analyze project</button>
      <button class="secondary open-project-button" data-project-id="${escapeHtml(project.project_id)}" type="button">Open JSON</button>
    </article>`;
}

function bindProjectButtons() {
  document.querySelectorAll(".analyze-project-button").forEach((button) => button.addEventListener("click", () => analyzeProject(button.dataset.projectId)));
  document.querySelectorAll(".open-project-button").forEach((button) => button.addEventListener("click", () => openProject(button.dataset.projectId)));
}

async function createProjectFromForm() {
  const body = {
    name: document.getElementById("projectName").value || "Untitled AI system",
    owner: document.getElementById("projectOwner").value,
    purpose: document.getElementById("projectPurpose").value,
    description: document.getElementById("projectDescription").value,
    users: document.getElementById("projectUsers").value,
    data_categories: document.getElementById("projectDataCategories").value,
    deployment_context: document.getElementById("projectDeploymentContext").value,
    risk_notes: document.getElementById("projectRiskNotes").value,
  };
  const response = await fetch("/projects", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  await loadProjects();
}

async function openProject(projectId) {
  const response = await fetch(`/projects/${encodeURIComponent(projectId)}`);
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  messagesEl.innerHTML = `<div class="trace-detail"><button class="secondary" onclick="loadProjects()" type="button">← Back to projects</button><h2>${escapeHtml(data.name)}</h2><details open><summary>Project JSON</summary><pre>${escapeHtml(JSON.stringify(data, null, 2))}</pre></details></div>`;
}

async function analyzeProject(projectId) {
  messagesEl.innerHTML = `<div class="empty-state"><strong>Analyzing saved project...</strong><p>The agent will use the stored AI-system profile as memory.</p></div>`;
  const response = await fetch(`/projects/${encodeURIComponent(projectId)}/analyze`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ top_k: Number(topKEl.value), candidate_k: Number(candidateKEl.value), retrieval_mode: retrievalModeEl.value }) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  messagesEl.innerHTML = "";
  appendMessage({ role: "assistant", content: data.answer, meta: `project analysis · risk: ${data.assessment.risk_level}`, mode: "projects", sources: data.sources, retrievalStrategy: data.retrieval_strategy, guardrails: data.guardrails, humanReview: data.human_review, toolCalls: data.tool_calls, runSteps: data.run_steps, traceId: data.trace_id, grounding: data.grounding, assessment: data.assessment });
}



async function createReviewFromLatest() {
  if (!state.latestAssistantPayload) {
    messagesEl.innerHTML = `<div class="empty-state"><strong>No latest answer available</strong><p>Run an Agent analysis first.</p></div>`;
    return;
  }
  const assessment = state.latestAssistantPayload.assessment || {};
  const humanReview = state.latestAssistantPayload.human_review || {};
  const body = {
    trace_id: state.latestAssistantPayload.trace_id,
    title: `Review: ${assessment.risk_level || "AI governance assessment"}`,
    risk_level: assessment.risk_level || "unknown",
    confidence: assessment.confidence ?? null,
    reviewer: humanReview.recommended_reviewer || "AI governance / legal / compliance reviewer",
    notes: (humanReview.reasons || []).join("; "),
    payload: state.latestAssistantPayload,
  };
  const response = await fetch("/reviews", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  await loadReviews();
}

async function loadReviews() {
  messagesEl.innerHTML = `<div class="empty-state"><strong>Loading reviews...</strong></div>`;
  try {
    const response = await fetch("/reviews?limit=100");
    const reviews = await response.json();
    if (!response.ok) throw new Error(reviews.detail || `HTTP ${response.status}`);
    messagesEl.innerHTML = reviews.length ? `<div class="trace-grid">${reviews.map(renderReviewCard).join("")}</div>` : `<div class="empty-state"><strong>No review items yet.</strong><p>Create one from an agent response or via the API.</p></div>`;
    bindReviewButtons();
  } catch (error) {
    messagesEl.innerHTML = `<div class="empty-state"><strong>Error loading reviews</strong><p>${escapeHtml(error.message)}</p></div>`;
  }
}

function renderReviewCard(review) {
  return `
    <article class="trace-card ${escapeHtml(review.status || "")}">
      <div class="trace-card-head"><strong>${escapeHtml(review.title || "Review")}</strong><span>${escapeHtml(review.status || "pending")}</span></div>
      <p>Risk: ${escapeHtml(review.risk_level || "unknown")} · Confidence: ${escapeHtml(String(review.confidence ?? "n/a"))}</p>
      <p>${escapeHtml(review.notes_preview || "")}</p>
      <div class="filter-tags"><span>project: ${escapeHtml(review.project_id || "n/a")}</span><span>trace: ${escapeHtml(review.trace_id || "n/a")}</span></div>
      <button class="secondary review-action-button" data-action="approve" data-review-id="${escapeHtml(review.review_id)}" type="button">Approve</button>
      <button class="secondary review-action-button" data-action="request-changes" data-review-id="${escapeHtml(review.review_id)}" type="button">Request changes</button>
      <button class="secondary danger-button review-action-button" data-action="reject" data-review-id="${escapeHtml(review.review_id)}" type="button">Reject</button>
    </article>`;
}

function bindReviewButtons() {
  document.querySelectorAll(".review-action-button").forEach((button) => button.addEventListener("click", () => transitionReview(button.dataset.reviewId, button.dataset.action)));
}

async function transitionReview(reviewId, action) {
  const notes = window.prompt("Reviewer notes", "Reviewed in UI") || "";
  const response = await fetch(`/reviews/${encodeURIComponent(reviewId)}/${encodeURIComponent(action)}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ reviewer: "ui_reviewer", notes }) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  await loadReviews();
}

async function loadReports() {
  messagesEl.innerHTML = `<div class="empty-state"><strong>Loading reports...</strong></div>`;
  try {
    const response = await fetch("/reports?limit=100");
    const reports = await response.json();
    if (!response.ok) throw new Error(reports.detail || `HTTP ${response.status}`);
    messagesEl.innerHTML = reports.length ? `<div class="trace-grid">${reports.map(renderReportCard).join("")}</div>` : `<div class="empty-state"><strong>No reports yet.</strong><p>Run an agent analysis, then click Create from latest response.</p></div>`;
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Error loading reports</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

function renderReportCard(report) {
  return `
    <article class="trace-card">
      <div class="trace-card-head"><strong>${escapeHtml(report.title || "Report")}</strong><span>${escapeHtml(report.format || "")}</span></div>
      <p>${escapeHtml(report.filename || "")}</p>
      <div class="filter-tags"><span>project: ${escapeHtml(report.project_id || "n/a")}</span><span>trace: ${escapeHtml(report.trace_id || "n/a")}</span></div>
      <a class="secondary link-button" href="/reports/${encodeURIComponent(report.report_id)}/download">Download</a>
    </article>`;
}

async function createReportFromLatest() {
  if (!state.latestAssistantPayload) {
    messagesEl.innerHTML = `<div class="empty-state"><strong>No latest answer available</strong><p>Run an Agent or RAG query first.</p></div>`;
    return;
  }
  const payload = {
    title: "AI Governance Assessment Report",
    format: reportFormatEl.value,
    trace_id: state.latestAssistantPayload.trace_id,
    payload: {
      title: "AI Governance Assessment Report",
      trace_id: state.latestAssistantPayload.trace_id,
      answer: state.latestAssistantPayload.content,
      sources: state.latestAssistantPayload.sources || [],
      tool_calls: state.latestAssistantPayload.tool_calls || [],
      human_review: state.latestAssistantPayload.human_review || {},
      grounding: state.latestAssistantPayload.grounding || {},
      assessment: state.latestAssistantPayload.assessment || { system_summary: state.latestAssistantPayload.content, risk_level: "see answer", confidence: "see answer" },
    },
  };
  const response = await fetch("/reports", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  await loadReports();
}

async function loadPrompts() {
  messagesEl.innerHTML = `<div class="empty-state"><strong>Loading prompts...</strong></div>`;
  try {
    const response = await fetch("/prompts");
    const prompts = await response.json();
    if (!response.ok) throw new Error(prompts.detail || `HTTP ${response.status}`);
    messagesEl.innerHTML = `<div class="trace-grid">${prompts.map(renderPromptCard).join("")}</div>`;
    document.querySelectorAll(".activate-prompt-button").forEach((button) => button.addEventListener("click", () => activatePrompt(button.dataset.name, button.dataset.version)));
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Error loading prompts</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

function renderPromptCard(prompt) {
  return `
    <article class="trace-card ${prompt.status === "active" ? "success" : ""}">
      <div class="trace-card-head"><strong>${escapeHtml(prompt.name)} ${escapeHtml(prompt.version)}</strong><span>${escapeHtml(prompt.status)}</span></div>
      <p>${escapeHtml(prompt.description || "")}</p>
      <details><summary>Prompt/policy text</summary><pre>${escapeHtml(prompt.text || "")}</pre></details>
      <button class="secondary activate-prompt-button" data-name="${escapeHtml(prompt.name)}" data-version="${escapeHtml(prompt.version)}" type="button">Activate</button>
    </article>`;
}

async function createPromptFromForm() {
  const body = { name: document.getElementById("promptName").value, version: document.getElementById("promptVersion").value, description: document.getElementById("promptDescription").value, text: document.getElementById("promptText").value, status: "draft" };
  const response = await fetch("/prompts", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  await loadPrompts();
}

async function activatePrompt(name, version) {
  const response = await fetch("/prompts/activate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name, version }) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  await loadPrompts();
}

async function loadPerformance() {
  messagesEl.innerHTML = `<div class="empty-state"><strong>Loading performance...</strong></div>`;
  try {
    const response = await fetch("/performance/summary?limit=200");
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
    const byType = Object.entries(data.by_type || {}).map(([type, item]) => `<tr><td>${escapeHtml(type)}</td><td>${escapeHtml(String(item.count))}</td><td>${escapeHtml(String(item.avg_duration_ms))}ms</td><td>${escapeHtml(String(item.max_duration_ms))}ms</td></tr>`).join("");
    const slowest = (data.slowest_runs || []).map((trace) => `<article class="trace-card"><div class="trace-card-head"><strong>${escapeHtml(trace.type_label || trace.run_type)}</strong><span>${escapeHtml(String(trace.duration_ms))}ms</span></div><p>${escapeHtml(trace.input_preview || "")}</p><button class="secondary open-trace-button" data-run-id="${escapeHtml(trace.run_id)}" type="button">Open trace</button></article>`).join("");
    messagesEl.innerHTML = `
      <div class="eval-detail"><h2>Performance summary</h2><div class="metric-grid"><span class="metric"><strong>${escapeHtml(String(data.completed_count))}</strong><small>completed traces</small></span><span class="metric"><strong>${escapeHtml(String(data.avg_duration_ms))}ms</strong><small>average latency</small></span></div><p>${escapeHtml(data.note || "")}</p></div>
      <div class="eval-table-wrap"><table class="eval-table"><thead><tr><th>Run type</th><th>Count</th><th>Avg latency</th><th>Max latency</th></tr></thead><tbody>${byType}</tbody></table></div>
      <h3>Slowest runs</h3><div class="trace-grid">${slowest}</div>`;
    bindTraceButtons();
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Error loading performance</strong><p>${escapeHtml(error.message)}</p></div>`; }
}


async function loadIngestionJobs() {
  try {
    const response = await fetch("/ingestion/jobs?limit=50");
    const jobs = await response.json();
    if (!response.ok) throw new Error(jobs.detail || `HTTP ${response.status}`);
    messagesEl.innerHTML = `<div class="empty-state"><strong>Background ingestion jobs</strong><p>${jobs.length} job(s) found.</p></div>` + jobs.map((job) => `
      <article class="message"><div class="message-header"><strong>${escapeHtml(job.title || job.filename || job.job_id)}</strong><small>${escapeHtml(job.status)} · ${escapeHtml(String(job.progress || 0))}%</small></div>
      <div class="message-content"><p><strong>Current step:</strong> ${escapeHtml(job.current_step || "n/a")}</p><p><strong>Job ID:</strong> ${escapeHtml(job.job_id)}</p>${job.error ? `<p class="warning"><strong>Error:</strong> ${escapeHtml(job.error)}</p>` : ""}</div></article>`).join("");
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Ingestion error</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

async function runMultiAgentReview() {
  const description = document.getElementById("multiAgentDescription").value.trim();
  const question = document.getElementById("multiAgentQuestion").value.trim() || "Assess legal and governance risks.";
  if (!description) { messagesEl.innerHTML = `<div class="empty-state"><strong>Missing description</strong><p>Describe an AI system first.</p></div>`; return; }
  messagesEl.innerHTML = `<div class="empty-state"><strong>Running multi-agent review...</strong><p>AI Act, GDPR, NIST and Critic specialists are reviewing the system.</p></div>`;
  try {
    const response = await fetch("/multi-agent/review", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ system_description: description, question, top_k: Number(topKEl.value), candidate_k: Number(candidateKEl.value), retrieval_mode: retrievalModeEl.value }) });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
    messagesEl.innerHTML = `<article class="message"><div class="message-header"><strong>Multi-agent review</strong><small>risk: ${escapeHtml(data.final_risk_level)} · ${escapeHtml(String(data.duration_ms))} ms</small></div><div class="message-content">${renderMarkdown(data.final_answer || "")}</div></article>` +
      (data.specialist_results || []).map((item) => `<article class="message"><div class="message-header"><strong>${escapeHtml(item.agent)}</strong><small>risk: ${escapeHtml(item.risk_level)} · confidence: ${escapeHtml(String(item.confidence))}</small></div><div class="message-content">${renderMarkdown(item.answer || "")}</div></article>`).join("");
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Multi-agent error</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

async function loadAuditLog() {
  try {
    const [summaryRes, eventsRes] = await Promise.all([fetch("/audit/summary"), fetch("/audit/events?limit=50")]);
    const summary = await summaryRes.json(); const events = await eventsRes.json();
    if (!summaryRes.ok) throw new Error(summary.detail || `HTTP ${summaryRes.status}`);
    if (!eventsRes.ok) throw new Error(events.detail || `HTTP ${eventsRes.status}`);
    messagesEl.innerHTML = `<div class="empty-state"><strong>Audit summary</strong><p>Total events: ${escapeHtml(String(summary.total || 0))}</p><pre>${escapeHtml(JSON.stringify(summary.by_action || {}, null, 2))}</pre></div>` +
      events.map((event) => `<article class="message"><div class="message-header"><strong>${escapeHtml(event.action)}</strong><small>${escapeHtml(event.status)} · ${new Date((event.timestamp || 0) * 1000).toLocaleString()}</small></div><div class="message-content"><p><strong>Actor:</strong> ${escapeHtml(event.actor)} (${escapeHtml(event.role)})</p><p><strong>Resource:</strong> ${escapeHtml(event.resource_type)} / ${escapeHtml(event.resource_id || "")}</p><pre>${escapeHtml(JSON.stringify(event.details || {}, null, 2))}</pre></div></article>`).join("");
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Audit error</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

async function loadOpsStatus() {
  try {
    const [readyRes, rolesRes] = await Promise.all([fetch("/deployment/readiness"), fetch("/auth/roles")]);
    const ready = await readyRes.json(); const roles = await rolesRes.json();
    if (!readyRes.ok) throw new Error(ready.detail || `HTTP ${readyRes.status}`);
    messagesEl.innerHTML = `<div class="empty-state"><strong>Deployment readiness</strong><pre>${escapeHtml(JSON.stringify(ready, null, 2))}</pre><strong>Roles</strong><pre>${escapeHtml(JSON.stringify(roles, null, 2))}</pre><p>Ops files added: Dockerfile, docker-compose.yml, Makefile, GitHub Actions eval gate, pytest suite.</p></div>`;
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Ops error</strong><p>${escapeHtml(error.message)}</p></div>`; }
}


async function loadDashboard() {
  messagesEl.innerHTML = `<div class="empty-state"><strong>Loading dashboard...</strong></div>`;
  try {
    const response = await fetch("/dashboard/summary");
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
    const cards = data.cards || {};
    const metrics = Object.entries(cards).map(([key, value]) => `<span class="metric"><strong>${escapeHtml(String(value ?? "n/a"))}</strong><small>${escapeHtml(key.replaceAll("_", " "))}</small></span>`).join("");
    const demo = (data.recommended_demo_flow || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("");
    const reviews = (data.pending_reviews || []).map((item) => `<article class="trace-card warning"><div class="trace-card-head"><strong>${escapeHtml(item.title || "Review")}</strong><span>${escapeHtml(item.status || "")}</span></div><p>${escapeHtml(item.risk_level || "")}</p></article>`).join("");
    const traces = (data.latest_traces || []).map((trace) => `<article class="trace-card"><div class="trace-card-head"><strong>${escapeHtml(trace.type_label || trace.run_type)}</strong><span>${escapeHtml(trace.status || "")}</span></div><p>${escapeHtml(trace.input_preview || "")}</p><button class="secondary open-trace-button" data-run-id="${escapeHtml(trace.run_id)}" type="button">Open trace</button></article>`).join("");
    messagesEl.innerHTML = `<div class="eval-detail"><h2>Portfolio dashboard</h2><div class="metric-grid">${metrics}</div><h3>Recommended demo flow</h3><ol>${demo}</ol></div><h3>Pending reviews</h3><div class="trace-grid">${reviews || `<p>No pending reviews.</p>`}</div><h3>Latest traces</h3><div class="trace-grid">${traces}</div>`;
    bindTraceButtons();
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Dashboard error</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

async function loadEvidenceDocuments() {
  messagesEl.innerHTML = `<div class="empty-state"><strong>Loading indexed documents...</strong></div>`;
  try {
    const response = await fetch("/evidence/documents?limit=3000");
    const docs = await response.json();
    if (!response.ok) throw new Error(docs.detail || `HTTP ${response.status}`);
    messagesEl.innerHTML = docs.length ? `<div class="trace-grid">${docs.map(renderEvidenceDocumentCard).join("")}</div>` : `<div class="empty-state"><strong>No indexed evidence found</strong><p>Run ingestion first.</p></div>`;
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Evidence error</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

function renderEvidenceDocumentCard(doc) {
  return `<article class="trace-card"><div class="trace-card-head"><strong>${escapeHtml(doc.title || doc.source_id)}</strong><span>${escapeHtml(String(doc.chunk_count || 0))} chunks</span></div><p>${escapeHtml(doc.sample_preview || "")}</p><div class="filter-tags"><span>${escapeHtml(doc.source_id || "")}</span><span>${escapeHtml(doc.category || "")}</span><span>${escapeHtml(doc.jurisdiction_code || "")}</span><span>${escapeHtml(String(doc.year || ""))}</span></div><button class="secondary evidence-chunks-button" data-source-id="${escapeHtml(doc.source_id)}" type="button">View chunks</button></article>`;
}

async function loadEvidenceChunks(sourceIdOverride) {
  const sid = sourceIdOverride || evidenceSourceIdEl.value.trim();
  const url = `/evidence/chunks?limit=120${sid ? `&source_id=${encodeURIComponent(sid)}` : ""}`;
  messagesEl.innerHTML = `<div class="empty-state"><strong>Loading chunks...</strong></div>`;
  try {
    const response = await fetch(url);
    const chunks = await response.json();
    if (!response.ok) throw new Error(chunks.detail || `HTTP ${response.status}`);
    messagesEl.innerHTML = chunks.length ? chunks.map(renderEvidenceChunk).join("") : `<div class="empty-state"><strong>No chunks found</strong></div>`;
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Chunk error</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

async function searchEvidence() {
  const query = evidenceQueryEl.value.trim();
  if (!query) { messagesEl.innerHTML = `<div class="empty-state"><strong>Missing query</strong><p>Enter a term like high-risk, Article 5, human oversight.</p></div>`; return; }
  const sid = evidenceSourceIdEl.value.trim();
  const url = `/evidence/search?query=${encodeURIComponent(query)}&limit=12${sid ? `&source_id=${encodeURIComponent(sid)}` : ""}`;
  messagesEl.innerHTML = `<div class="empty-state"><strong>Searching evidence...</strong></div>`;
  try {
    const response = await fetch(url);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
    messagesEl.innerHTML = `<div class="empty-state"><strong>Evidence search</strong><p>${escapeHtml(String(data.count))} chunk(s) matched.</p></div>` + (data.chunks || []).map(renderEvidenceChunk).join("");
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Search error</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

function renderEvidenceChunk(chunk) {
  return `<article class="message"><div class="message-header"><strong>${escapeHtml(chunk.citation || chunk.title || "Chunk")}</strong><small>${escapeHtml(chunk.source_id || "")} · chunk ${escapeHtml(String(chunk.chunk_index ?? ""))}</small></div><div class="message-content"><p>${escapeHtml(chunk.preview || "")}</p><div class="filter-tags"><span>${escapeHtml(chunk.category || "")}</span><span>${escapeHtml(chunk.jurisdiction_code || "")}</span><span>keyword ${escapeHtml(String(chunk.keyword_score || 0))}</span><span>vector ${escapeHtml(String(chunk.vector_score || 0))}</span></div></div></article>`;
}

async function loadExperiments() {
  messagesEl.innerHTML = `<div class="empty-state"><strong>Loading experiments...</strong></div>`;
  try {
    const response = await fetch("/experiments?limit=30");
    const runs = await response.json();
    if (!response.ok) throw new Error(runs.detail || `HTTP ${response.status}`);
    messagesEl.innerHTML = runs.length ? `<div class="trace-grid">${runs.map((run) => `<article class="trace-card"><div class="trace-card-head"><strong>${escapeHtml(run.question || "Experiment")}</strong><span>${escapeHtml(run.winner?.name || "")}</span></div><p>${escapeHtml(run.created_at || "")}</p><button class="secondary experiment-open-button" data-experiment-id="${escapeHtml(run.experiment_id)}" type="button">Open</button></article>`).join("")}</div>` : `<div class="empty-state"><strong>No experiments yet</strong><p>Run one to compare retrieval configs.</p></div>`;
    bindExperimentButtons();
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Experiments error</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

async function runExperiment() {
  const question = experimentQuestionEl.value.trim();
  if (!question) { messagesEl.innerHTML = `<div class="empty-state"><strong>Missing question</strong></div>`; return; }
  const expected = experimentExpectedSourcesEl.value.split(",").map((x) => x.trim()).filter(Boolean);
  messagesEl.innerHTML = `<div class="empty-state"><strong>Running experiment...</strong><p>This may call the LLM more than once if answer generation is enabled.</p></div>`;
  try {
    const response = await fetch("/experiments/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question, expected_source_ids: expected, generate_answers: experimentGenerateAnswersEl.checked }) });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
    renderExperimentDetail(data);
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Experiment error</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

function renderExperimentDetail(data) {
  const rows = (data.results || []).map((item) => `<tr><td>${escapeHtml(item.name)}</td><td>${escapeHtml(String(item.source_count))}</td><td>${escapeHtml(String(item.source_hit_rate ?? "n/a"))}</td><td>${escapeHtml(String(item.grounding_support_score ?? "n/a"))}</td><td>${escapeHtml(String(item.latency_ms))}ms</td></tr>`).join("");
  const cards = (data.results || []).map((item) => `<article class="trace-card"><div class="trace-card-head"><strong>${escapeHtml(item.name)}</strong><span>${escapeHtml(String(item.latency_ms))}ms</span></div><p>sources: ${escapeHtml((item.source_ids || []).join(", "))}</p><p>${escapeHtml(item.answer_preview || "")}</p></article>`).join("");
  messagesEl.innerHTML = `<div class="eval-detail"><h2>Experiment result</h2><p><strong>Winner:</strong> ${escapeHtml(data.winner?.name || "n/a")} — ${escapeHtml(data.winner?.reason || "")}</p><div class="eval-table-wrap"><table class="eval-table"><thead><tr><th>Config</th><th>Sources</th><th>Source hit</th><th>Grounding</th><th>Latency</th></tr></thead><tbody>${rows}</tbody></table></div></div><div class="trace-grid">${cards}</div>`;
}

function bindExperimentButtons() {
  document.querySelectorAll(".experiment-open-button").forEach((button) => button.addEventListener("click", async () => {
    const response = await fetch(`/experiments/${encodeURIComponent(button.dataset.experimentId)}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
    renderExperimentDetail(data);
  }));
}

async function loadSecurityConfig() {
  messagesEl.innerHTML = `<div class="empty-state"><strong>Loading security diagnostics...</strong></div>`;
  try {
    const response = await fetch("/security/config");
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
    messagesEl.innerHTML = `<div class="empty-state"><strong>Security diagnostics: ${escapeHtml(data.status)}</strong><pre>${escapeHtml(JSON.stringify(data, null, 2))}</pre></div>`;
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Security error</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

async function redactTextFromForm() {
  const text = redactInputEl.value || "";
  const response = await fetch("/security/redact", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  messagesEl.innerHTML = `<div class="empty-state"><strong>Redacted output</strong><pre>${escapeHtml(data.redacted || "")}</pre></div>`;
}

composerEl.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (state.isLoading) return;
  if (!state.currentConversationId) await createConversation(state.mode);
  const question = inputEl.value.trim();
  if (!question) return;
  appendMessage({ role: "user", content: question, meta: state.mode, mode: state.mode });
  inputEl.value = "";
  setLoading(true);
  const processingEl = showProcessingSteps(state.mode);
  try {
    if (state.mode === "agent") await sendAgentAnalysis(question);
    else if (state.mode === "rag") await sendRagQuestion(question);
    else await sendNormalChat(question);
  } catch (error) { appendMessage({ role: "assistant", content: error.message, meta: "Error", mode: state.mode, isError: true }); }
  finally { if (processingEl) processingEl.remove(); setLoading(false); inputEl.focus(); }
});

inputEl.addEventListener("keydown", (event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); composerEl.requestSubmit(); } });
clearButton.addEventListener("click", clearMessages);
document.querySelectorAll(".mode-button").forEach((button) => button.addEventListener("click", () => setMode(button.dataset.mode)));

if (conversationSelect) conversationSelect.addEventListener("change", () => loadConversation(conversationSelect.value));
if (newConversationButton) newConversationButton.addEventListener("click", () => createConversation(state.mode));
if (refreshConversationsButton) refreshConversationsButton.addEventListener("click", () => loadConversations(state.currentConversationId));
if (deleteConversationButton) deleteConversationButton.addEventListener("click", async () => {
  if (!state.currentConversationId) return;
  const ok = window.confirm("Delete this saved chat? This removes it from data/chats.");
  if (!ok) return;
  await fetch(`/conversations/${encodeURIComponent(state.currentConversationId)}`, { method: "DELETE" });
  state.currentConversationId = null;
  state.localMessages = [];
  await loadConversations();
  if (state.conversations.length) await loadConversation(state.conversations[0].conversation_id);
  else await createConversation(state.mode);
});

document.addEventListener("click", (event) => {
  const button = event.target.closest(".trace-open-inline");
  if (button && button.dataset.traceId) {
    setMode("traces");
    loadTraceView(button.dataset.traceId);
  }
});

uploadControlsEl.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!state.currentConversationId) await createConversation("upload");
  const file = document.getElementById("uploadFile").files[0];
  if (!file) { appendMessage({ role: "assistant", content: "Choose a file first.", meta: "Upload", mode: "upload", isError: true }); return; }
  const form = new FormData();
  form.append("file", file);
  form.append("title", document.getElementById("uploadTitle").value || file.name);
  form.append("category", document.getElementById("uploadCategory").value);
  form.append("document_type", document.getElementById("uploadDocumentType").value);
  form.append("source_type", document.getElementById("uploadSourceType").value);
  form.append("jurisdiction", document.getElementById("uploadJurisdiction").value);
  form.append("jurisdiction_code", document.getElementById("uploadJurisdictionCode").value);
  form.append("region", document.getElementById("uploadRegion").value);
  form.append("publisher", document.getElementById("uploadPublisher").value);
  form.append("year", document.getElementById("uploadYear").value);
  form.append("language", document.getElementById("uploadLanguage").value);
  form.append("legal_status", document.getElementById("uploadLegalStatus").value);
  form.append("topics", document.getElementById("uploadTopics").value);
  form.append("official", document.getElementById("uploadOfficial").checked ? "true" : "false");
  appendMessage({ role: "user", content: `Upload ${file.name}`, meta: "Upload", mode: "upload" });
  try {
    const response = await fetch("/documents/upload", { method: "POST", body: form });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
    appendMessage({ role: "assistant", content: `Indexed ${data.chunks_indexed} chunks for ${data.title}. Source ID: ${data.source_id}`, meta: "Upload complete", mode: "upload" });
    await loadMetadataOptions(); await checkHealth();
  } catch (error) { appendMessage({ role: "assistant", content: error.message, meta: "Upload error", mode: "upload", isError: true }); }
});

if (clearFiltersButton) clearFiltersButton.addEventListener("click", () => { clearAllFilters(); });
filters.source_id.addEventListener("change", () => { if (filters.source_id.value.trim()) clearMetadataFiltersExceptSource(); });

if (createProjectButton) createProjectButton.addEventListener("click", () => createProjectFromForm().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Project error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (refreshProjectsButton) refreshProjectsButton.addEventListener("click", loadProjects);
if (createReviewButton) createReviewButton.addEventListener("click", () => createReviewFromLatest().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Review error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (refreshReviewsButton) refreshReviewsButton.addEventListener("click", loadReviews);
if (createReportButton) createReportButton.addEventListener("click", () => createReportFromLatest().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Report error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (refreshReportsButton) refreshReportsButton.addEventListener("click", loadReports);
if (createPromptButton) createPromptButton.addEventListener("click", () => createPromptFromForm().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Prompt error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (refreshPromptsButton) refreshPromptsButton.addEventListener("click", loadPrompts);
if (refreshPerformanceButton) refreshPerformanceButton.addEventListener("click", loadPerformance);
if (refreshIngestionButton) refreshIngestionButton.addEventListener("click", loadIngestionJobs);
if (runMultiAgentButton) runMultiAgentButton.addEventListener("click", runMultiAgentReview);
if (refreshAuditButton) refreshAuditButton.addEventListener("click", loadAuditLog);
if (refreshOpsButton) refreshOpsButton.addEventListener("click", loadOpsStatus);
if (refreshDashboardButton) refreshDashboardButton.addEventListener("click", loadDashboard);
if (loadEvidenceDocsButton) loadEvidenceDocsButton.addEventListener("click", loadEvidenceDocuments);
if (loadEvidenceChunksButton) loadEvidenceChunksButton.addEventListener("click", () => loadEvidenceChunks());
if (searchEvidenceButton) searchEvidenceButton.addEventListener("click", searchEvidence);
document.addEventListener("click", (event) => { const b = event.target.closest(".evidence-chunks-button"); if (b) loadEvidenceChunks(b.dataset.sourceId); });
if (runExperimentButton) runExperimentButton.addEventListener("click", runExperiment);
if (refreshExperimentsButton) refreshExperimentsButton.addEventListener("click", loadExperiments);
if (refreshSecurityButton) refreshSecurityButton.addEventListener("click", loadSecurityConfig);
if (redactButton) redactButton.addEventListener("click", () => redactTextFromForm().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Redaction error</strong><p>${escapeHtml(error.message)}</p></div>`; }));

if (runEvalsButton) runEvalsButton.addEventListener("click", runEvaluations);
if (refreshEvalsButton) refreshEvalsButton.addEventListener("click", loadEvaluationDashboard);
if (exportEvalJsonButton) exportEvalJsonButton.addEventListener("click", () => downloadEvaluation(state.latestEvalRunId, "json"));
if (exportEvalCsvButton) exportEvalCsvButton.addEventListener("click", () => downloadEvaluation(state.latestEvalRunId, "csv"));
if (exportEvalMdButton) exportEvalMdButton.addEventListener("click", () => downloadEvaluation(state.latestEvalRunId, "md"));

setMode("agent");
checkHealth();
loadMetadataOptions();
initConversations();
