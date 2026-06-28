const state = {
  mode: "agent",
  chatHistory: [],
  isLoading: false,
  latestEvalRunId: null,
  sourcesById: {},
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

const agentControlsEl = document.getElementById("agentControls");
const ragControlsEl = document.getElementById("ragControls");
const chatControlsEl = document.getElementById("chatControls");
const uploadControlsEl = document.getElementById("uploadControls");
const evalControlsEl = document.getElementById("evalControls");
const runEvalsButton = document.getElementById("runEvalsButton");
const refreshEvalsButton = document.getElementById("refreshEvalsButton");
const exportEvalJsonButton = document.getElementById("exportEvalJsonButton");
const exportEvalCsvButton = document.getElementById("exportEvalCsvButton");
const exportEvalMdButton = document.getElementById("exportEvalMdButton");
const clearFiltersButton = document.getElementById("clearFiltersButton");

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
  composerEl.classList.toggle("hidden", mode === "upload" || mode === "traces" || mode === "evals");

  if (mode === "agent") inputEl.placeholder = "Optional: ask what you want the agent to analyse. The system description above is the main input.";
  if (mode === "rag") inputEl.placeholder = "Ask something like: What practices are prohibited under the EU AI Act?";
  if (mode === "chat") inputEl.placeholder = "Ask Gemini anything...";

  messagesEl.innerHTML = "";
  if (mode === "traces") loadTraces();
  else if (mode === "evals") loadEvaluationDashboard();
  else renderEmptyState();
}

function renderEmptyState() {
  const contentByMode = {
    agent: {
      title: "Agent Workbench mode",
      text: "The agent runs a multi-step workflow: input guardrails → classify system → call document-search tool → structured assessment → output guardrails → human-review decision.",
      examples: [
        "Describe an AI recruitment screening system above, then ask: Is this high-risk?",
        "Analyze a chatbot that gives medical triage recommendations.",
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
    evals: {
      title: "Evaluation dashboard",
      text: "Run the project evaluation suite from the UI, inspect pass/fail checks, latency, expected sources and answer previews, then export the run.",
      examples: ["Click Run evaluations.", "Export the latest run as Markdown to include in your portfolio README."],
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
  messagesEl.innerHTML = "";
  if (state.mode === "chat") state.chatHistory = [];
  if (state.mode === "traces") loadTraces();
  else if (state.mode === "evals") loadEvaluationDashboard();
  else renderEmptyState();
}

function appendMessage({ role, content, meta = "", sources = [], appliedFilters = {}, retrievalStrategy = null, guardrails = null, humanReview = null, toolCalls = [], runSteps = [], traceId = null, isError = false }) {
  const emptyState = messagesEl.querySelector(".empty-state");
  if (emptyState) emptyState.remove();
  const node = messageTemplate.content.firstElementChild.cloneNode(true);
  node.classList.add(role === "user" ? "user" : "assistant");
  if (isError) node.classList.add("error");
  node.querySelector(".message-role").textContent = role === "user" ? "You" : "Assistant";
  node.querySelector(".message-meta").textContent = meta;
  node.querySelector(".message-content").innerHTML = renderMarkdown(content);

  const detailsEl = node.querySelector(".applied-filters");
  const detailParts = [];
  if (traceId) detailParts.push(`<strong>Trace</strong><div class="filter-tags"><span>${escapeHtml(traceId)}</span></div>`);
  if (runSteps && runSteps.length) detailParts.push(renderRunSteps(runSteps));
  if (retrievalStrategy) detailParts.push(renderStrategy(retrievalStrategy));
  if (guardrails) detailParts.push(renderGuardrails(guardrails));
  if (humanReview) detailParts.push(renderHumanReview(humanReview));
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
      <span>reranker: ${escapeHtml(String(strategy.llm_reranker_status || "unknown"))}</span>
      <span>w: v=${escapeHtml(String(weights.vector ?? "n/a"))}, m=${escapeHtml(String(weights.metadata ?? "n/a"))}, r=${escapeHtml(String(weights.reranker ?? "n/a"))}</span>
    </div>`;
}

function renderGuardrails(guardrails) {
  const warnings = [...((guardrails.input || {}).warnings || []), ...((guardrails.output || {}).warnings || [])];
  return `<strong>Guardrails</strong><div class="filter-tags">${warnings.length ? warnings.map((w) => `<span>${escapeHtml(w)}</span>`).join("") : "<span>passed</span>"}</div>`;
}

function renderHumanReview(review) {
  const reasons = review.reasons || [];
  return `<strong>Human-in-the-loop</strong><div class="filter-tags"><span>${review.required ? "review required" : "no review required"}</span>${reasons.map((r) => `<span>${escapeHtml(r)}</span>`).join("")}</div>`;
}

function renderToolCalls(toolCalls) {
  return `<strong>Tool calls</strong><div class="filter-tags">${toolCalls.map((call) => `<span>${escapeHtml(call.name)}: ${escapeHtml(call.result_summary || "ok")}</span>`).join("")}</div>`;
}

function renderSourceCard(source) {
  const topics = Array.isArray(source.topics) ? source.topics.join(", ") : "";
  const retrievalSources = Array.isArray(source.retrieval_sources) ? source.retrieval_sources.join(", ") : "";
  return `
    <div class="source-card">
      <a href="${escapeHtml(source.url)}" target="_blank" rel="noreferrer">[${escapeHtml(source.label)}] ${escapeHtml(source.title)}</a>
      <small>${escapeHtml(source.category || "unknown")} · ${escapeHtml(source.jurisdiction_code || source.jurisdiction || "unknown")} · ${escapeHtml(String(source.year || "n/a"))} · pages ${escapeHtml(formatPages(source))} · chunk ${escapeHtml(String(source.chunk_index))}</small>
      <div class="score-grid">
        <span>Hybrid <strong>${formatScore(source.hybrid_score ?? source.score)}</strong></span>
        <span>Vector <strong>${formatScore(source.vector_score)}</strong></span>
        <span>Keyword <strong>${formatScore(source.keyword_score)}</strong></span>
        <span>Metadata <strong>${formatScore(source.metadata_score)}</strong></span>
        <span>Reranker <strong>${formatScore(source.reranker_score)}</strong></span>
      </div>
      <small>${escapeHtml(source.source_type || "")} ${topics ? "· " + escapeHtml(topics) : ""} ${retrievalSources ? "· retrieved by: " + escapeHtml(retrievalSources) : ""}</small>
      <p>${escapeHtml(source.preview || "")}</p>
    </div>`;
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
    statusDot.classList.add("ok"); statusDot.classList.remove("error");
    statusText.textContent = "API online";
    modelText.textContent = `${data.provider} · ${data.model}`;
    const ragResponse = await fetch("/rag/stats");
    if (ragResponse.ok) {
      const ragData = await ragResponse.json();
      modelText.textContent = `${data.provider} · ${data.model} · Qdrant: ${ragData.chunks} chunks`;
    }
  } catch (error) {
    statusDot.classList.add("error"); statusDot.classList.remove("ok");
    statusText.textContent = "API error"; modelText.textContent = error.message;
  }
}

async function loadMetadataOptions() {
  try {
    const response = await fetch("/rag/metadata");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    fillSelect(filters.source_id, data.options.source_id, "All documents");
    fillSelect(filters.category, data.options.category, "All categories");
    fillSelect(filters.jurisdiction_code, data.options.jurisdiction_code, "All jurisdictions");
    fillSelect(filters.source_type, data.options.source_type, "All source types");
    fillSelect(filters.topic, data.options.topic, "All topics");
    state.sourcesById = Object.fromEntries((data.sources || []).map((source) => [source.id, source]));
  } catch (error) { console.warn("Could not load metadata options", error); }
}
function fillSelect(selectEl, options = [], placeholder = "All") { selectEl.innerHTML = `<option value="">${escapeHtml(placeholder)}</option>` + options.map((option) => `<option value="${escapeHtml(option.value)}">${escapeHtml(option.label)}</option>`).join(""); }

function clearMetadataFiltersExceptSource() {
  for (const [key, element] of Object.entries(filters)) {
    if (key === "source_id") continue;
    element.value = "";
  }
}

function clearAllFilters() {
  for (const element of Object.values(filters)) element.value = "";
}

function buildFiltersPayload() {
  const payload = {};
  const selectedSource = filters.source_id.value.trim();

  // A concrete document selection is already the strongest possible filter.
  // Sending source_id together with stale category/jurisdiction/topic values can create
  // impossible combinations, e.g. NIST source_id + EU jurisdiction + principles category.
  if (selectedSource) return { source_id: selectedSource };

  for (const [key, element] of Object.entries(filters)) {
    const rawValue = element.value.trim();
    if (!rawValue) continue;
    payload[key] = key === "year_from" || key === "year_to" ? Number(rawValue) : rawValue;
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
    use_reranker: Boolean(useRerankerEl.checked),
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
  appendMessage({ role: "assistant", content: data.answer, meta: `${data.sources.length} source(s)`, sources: data.sources, appliedFilters: data.applied_filters, retrievalStrategy: data.retrieval_strategy, guardrails: data.guardrails, runSteps: data.run_steps || [], traceId: data.trace_id });
}

async function sendAgentAnalysis(question) {
  const systemDescription = systemDescriptionEl.value.trim() || question;
  const filterPayload = buildFiltersPayload();
  const body = { system_description: systemDescription, question: agentQuestionEl.value.trim() || question, top_k: Number(topKEl.value), candidate_k: Number(candidateKEl.value), retrieval_mode: retrievalModeEl.value, filters: Object.keys(filterPayload).length > 0 ? filterPayload : null };
  const response = await fetch("/agent/analyze", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  appendMessage({ role: "assistant", content: data.answer, meta: `risk: ${data.assessment.risk_level} · confidence: ${Number(data.assessment.confidence).toFixed(2)}`, sources: data.sources, retrievalStrategy: data.retrieval_strategy, guardrails: data.guardrails, humanReview: data.human_review, toolCalls: data.tool_calls, runSteps: data.run_steps || [], traceId: data.trace_id });
}

async function sendNormalChat(question) {
  if (state.chatHistory.length === 0) state.chatHistory.push({ role: "system", content: systemPromptEl.value });
  state.chatHistory.push({ role: "user", content: question });
  const response = await fetch("/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ messages: state.chatHistory }) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  state.chatHistory.push({ role: "assistant", content: data.answer });
  appendMessage({ role: "assistant", content: data.answer, meta: `${data.provider} · ${data.model}` });
}


function updateEvalExportButtons(runId) {
  state.latestEvalRunId = runId || null;
  [exportEvalJsonButton, exportEvalCsvButton, exportEvalMdButton].forEach((button) => {
    if (button) button.disabled = !state.latestEvalRunId;
  });
}

function formatPercent(value) {
  return `${(Number(value || 0) * 100).toFixed(1)}%`;
}

function renderEvalRun(run) {
  const summary = run.summary || {};
  const resultClass = Number(summary.failed || 0) === 0 ? "ok" : "warning";
  return `
    <article class="message assistant eval-run-card" data-run-id="${escapeHtml(run.run_id)}">
      <div class="message-header">
        <strong>${escapeHtml(run.run_id)}</strong>
        <small>${escapeHtml(String(run.duration_ms || "n/a"))}ms</small>
      </div>
      <div class="metric-grid">
        <span class="metric ${resultClass}"><strong>${escapeHtml(String(summary.passed || 0))}/${escapeHtml(String(summary.total || 0))}</strong><small>passed</small></span>
        <span class="metric"><strong>${escapeHtml(formatPercent(summary.pass_rate))}</strong><small>pass rate</small></span>
        <span class="metric"><strong>${escapeHtml(String(summary.failed || 0))}</strong><small>failed</small></span>
        <span class="metric"><strong>${escapeHtml(String(summary.avg_latency_ms || 0))}ms</strong><small>avg latency</small></span>
      </div>
      <div class="eval-actions">
        <button class="secondary view-eval-button" type="button" data-run-id="${escapeHtml(run.run_id)}">View details</button>
        <button class="secondary export-eval-button" type="button" data-run-id="${escapeHtml(run.run_id)}" data-format="json">JSON</button>
        <button class="secondary export-eval-button" type="button" data-run-id="${escapeHtml(run.run_id)}" data-format="csv">CSV</button>
        <button class="secondary export-eval-button" type="button" data-run-id="${escapeHtml(run.run_id)}" data-format="md">MD</button>
      </div>
    </article>`;
}

function renderEvalDetail(run) {
  const summary = run.summary || {};
  updateEvalExportButtons(run.run_id);
  messagesEl.innerHTML = `
    <div class="eval-summary-panel">
      <div>
        <p class="eyebrow">Evaluation run</p>
        <h2>${escapeHtml(run.run_id)}</h2>
      </div>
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
    messagesEl.innerHTML = traces.length ? traces.map((trace) => `
      <article class="message assistant">
        <div class="message-header"><strong>${escapeHtml(trace.run_type)}</strong><small>${escapeHtml(trace.status)} · ${escapeHtml(String(trace.duration_ms || "running"))}ms</small></div>
        <div class="message-content">${escapeHtml(trace.question || "No input preview")}</div>
        <div class="applied-filters"><strong>Trace ID</strong><div class="filter-tags"><span>${escapeHtml(trace.run_id)}</span><span>${escapeHtml(String(trace.event_count))} events</span></div></div>
      </article>`).join("") : `<div class="empty-state"><strong>No traces yet.</strong><p>Run a RAG or Agent query first.</p></div>`;
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Error loading traces</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

composerEl.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (state.isLoading) return;
  const question = inputEl.value.trim();
  if (!question) return;
  appendMessage({ role: "user", content: question, meta: state.mode });
  inputEl.value = "";
  setLoading(true);
  const processingEl = showProcessingSteps(state.mode);
  try {
    if (state.mode === "agent") await sendAgentAnalysis(question);
    else if (state.mode === "rag") await sendRagQuestion(question);
    else await sendNormalChat(question);
  } catch (error) { appendMessage({ role: "assistant", content: error.message, meta: "Error", isError: true }); }
  finally { if (processingEl) processingEl.remove(); setLoading(false); inputEl.focus(); }
});

inputEl.addEventListener("keydown", (event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); composerEl.requestSubmit(); } });
clearButton.addEventListener("click", clearMessages);
document.querySelectorAll(".mode-button").forEach((button) => button.addEventListener("click", () => setMode(button.dataset.mode)));

uploadControlsEl.addEventListener("submit", async (event) => {
  event.preventDefault();
  const file = document.getElementById("uploadFile").files[0];
  if (!file) { appendMessage({ role: "assistant", content: "Choose a file first.", meta: "Upload", isError: true }); return; }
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
  appendMessage({ role: "user", content: `Upload ${file.name}`, meta: "Upload" });
  try {
    const response = await fetch("/documents/upload", { method: "POST", body: form });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
    appendMessage({ role: "assistant", content: `Indexed ${data.chunks_indexed} chunks for ${data.title}. Source ID: ${data.source_id}`, meta: "Upload complete" });
    await loadMetadataOptions(); await checkHealth();
  } catch (error) { appendMessage({ role: "assistant", content: error.message, meta: "Upload error", isError: true }); }
});

if (clearFiltersButton) clearFiltersButton.addEventListener("click", () => { clearAllFilters(); });
filters.source_id.addEventListener("change", () => { if (filters.source_id.value.trim()) clearMetadataFiltersExceptSource(); });

if (runEvalsButton) runEvalsButton.addEventListener("click", runEvaluations);
if (refreshEvalsButton) refreshEvalsButton.addEventListener("click", loadEvaluationDashboard);
if (exportEvalJsonButton) exportEvalJsonButton.addEventListener("click", () => downloadEvaluation(state.latestEvalRunId, "json"));
if (exportEvalCsvButton) exportEvalCsvButton.addEventListener("click", () => downloadEvaluation(state.latestEvalRunId, "csv"));
if (exportEvalMdButton) exportEvalMdButton.addEventListener("click", () => downloadEvaluation(state.latestEvalRunId, "md"));

setMode("agent");
checkHealth();
loadMetadataOptions();
