const state = {
  mode: "rag",
  chatHistory: [],
  isLoading: false,
  metadataLoaded: false,
};

const messagesEl = document.getElementById("messages");
const composerEl = document.getElementById("composer");
const inputEl = document.getElementById("questionInput");
const sendButton = document.getElementById("sendButton");
const clearButton = document.getElementById("clearButton");
const topKEl = document.getElementById("topK");
const candidateKEl = document.getElementById("candidateK");
const useRerankerEl = document.getElementById("useReranker");
const vectorWeightEl = document.getElementById("vectorWeight");
const metadataWeightEl = document.getElementById("metadataWeight");
const rerankerWeightEl = document.getElementById("rerankerWeight");
const ragControlsEl = document.getElementById("ragControls");
const chatControlsEl = document.getElementById("chatControls");
const systemPromptEl = document.getElementById("systemPrompt");
const messageTemplate = document.getElementById("messageTemplate");
const statusDot = document.getElementById("statusDot");
const statusText = document.getElementById("statusText");
const modelText = document.getElementById("modelText");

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
  document.querySelectorAll(".mode-button").forEach((button) => {
    button.classList.toggle("active", button.dataset.mode === mode);
  });

  const isRag = mode === "rag";
  ragControlsEl.classList.toggle("hidden", !isRag);
  chatControlsEl.classList.toggle("hidden", isRag);
  inputEl.placeholder = isRag
    ? "Ask something like: What practices are prohibited under the EU AI Act?"
    : "Ask Gemini anything...";

  renderEmptyState();
}

function renderEmptyState() {
  if (messagesEl.children.length > 0) return;

  const examples = state.mode === "rag"
    ? [
        "What practices are prohibited under the EU AI Act?",
        "What does the AI Act say about high-risk AI systems?",
        "Compare the EU AI Act and NIST AI RMF approach to risk.",
      ]
    : [
        "Explain AI agents simply.",
        "Give me ideas for an agentic automation portfolio project.",
        "Summarize the difference between RAG and agents.",
      ];

  messagesEl.innerHTML = `
    <div class="empty-state">
      <strong>${state.mode === "rag" ? "Hybrid RAG mode" : "Normal chat mode"}</strong>
      <p>${state.mode === "rag"
        ? "Qdrant retrieves candidates, then hybrid reranking combines vector similarity, metadata relevance, and an optional Gemini reranker before answering."
        : "Chat directly with Gemini without retrieval."}</p>
      <p><strong>Try:</strong></p>
      <ul>${examples.map((example) => `<li>${example}</li>`).join("")}</ul>
    </div>
  `;
}

function clearMessages() {
  messagesEl.innerHTML = "";
  if (state.mode === "chat") {
    state.chatHistory = [];
  }
  renderEmptyState();
}

function appendMessage({ role, content, meta = "", sources = [], appliedFilters = {}, retrievalStrategy = null, isError = false }) {
  const emptyState = messagesEl.querySelector(".empty-state");
  if (emptyState) emptyState.remove();

  const node = messageTemplate.content.firstElementChild.cloneNode(true);
  node.classList.add(role === "user" ? "user" : "assistant");
  if (isError) node.classList.add("error");

  node.querySelector(".message-role").textContent = role === "user" ? "You" : "Assistant";
  node.querySelector(".message-meta").textContent = meta;
  node.querySelector(".message-content").textContent = content;

  const appliedFiltersEl = node.querySelector(".applied-filters");
  const activeFilters = Object.entries(appliedFilters || {}).filter(([, value]) => value !== null && value !== "");
  const strategyHtml = retrievalStrategy ? renderStrategy(retrievalStrategy) : "";

  if (activeFilters.length === 0 && !strategyHtml) {
    appliedFiltersEl.remove();
  } else {
    appliedFiltersEl.innerHTML = `
      ${strategyHtml}
      ${activeFilters.length > 0 ? `
        <strong>Applied filters</strong>
        <div class="filter-tags">
          ${activeFilters.map(([key, value]) => `<span>${escapeHtml(key)}: ${escapeHtml(String(value))}</span>`).join("")}
        </div>
      ` : ""}
    `;
  }

  const sourcesEl = node.querySelector(".sources");
  if (sources.length === 0) {
    sourcesEl.remove();
  } else {
    sourcesEl.innerHTML = sources.map((source) => {
      const topics = Array.isArray(source.topics) ? source.topics.join(", ") : "";
      const matchedTerms = Array.isArray(source.metadata_matched_terms)
        ? source.metadata_matched_terms.join(", ")
        : "";
      return `
        <div class="source-card">
          <a href="${escapeHtml(source.url)}" target="_blank" rel="noreferrer">
            [${escapeHtml(source.label)}] ${escapeHtml(source.title)}
          </a>
          <small>
            ${escapeHtml(source.category || "unknown")} ·
            ${escapeHtml(source.jurisdiction_code || source.jurisdiction || "unknown")} ·
            ${escapeHtml(String(source.year || "n/a"))} ·
            pages ${escapeHtml(formatPages(source))} ·
            chunk ${escapeHtml(String(source.chunk_index))}
          </small>
          <div class="score-grid">
            <span>Hybrid <strong>${formatScore(source.hybrid_score ?? source.score)}</strong></span>
            <span>Vector <strong>${formatScore(source.vector_score)}</strong></span>
            <span>Metadata <strong>${formatScore(source.metadata_score)}</strong></span>
            <span>Reranker <strong>${formatScore(source.reranker_score)}</strong></span>
          </div>
          <small>${escapeHtml(source.source_type || "")} ${topics ? "· " + escapeHtml(topics) : ""}</small>
          ${matchedTerms ? `<small>Metadata matched terms: ${escapeHtml(matchedTerms)}</small>` : ""}
          <p>${escapeHtml(source.preview || "")}</p>
        </div>
      `;
    }).join("");
  }

  messagesEl.appendChild(node);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function renderStrategy(strategy) {
  const weights = strategy.weights || {};
  return `
    <strong>Retrieval strategy</strong>
    <div class="filter-tags">
      <span>${escapeHtml(strategy.type || "hybrid_reranking")}</span>
      <span>candidates: ${escapeHtml(String(strategy.candidate_count ?? "n/a"))}</span>
      <span>LLM reranked: ${escapeHtml(String(strategy.llm_reranked_count ?? 0))}</span>
      <span>reranker: ${escapeHtml(String(strategy.llm_reranker_status || "unknown"))}</span>
      <span>w: v=${escapeHtml(String(weights.vector ?? "n/a"))}, m=${escapeHtml(String(weights.metadata ?? "n/a"))}, r=${escapeHtml(String(weights.reranker ?? "n/a"))}</span>
    </div>
  `;
}

function formatScore(value) {
  const number = Number(value || 0);
  return number.toFixed(4);
}

function formatPages(source) {
  if (!source.page_start && !source.page_end) return "n/a";
  if (source.page_start === source.page_end) return String(source.page_start);
  return `${source.page_start || "?"}-${source.page_end || "?"}`;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function setLoading(isLoading) {
  state.isLoading = isLoading;
  sendButton.disabled = isLoading;
  sendButton.textContent = isLoading ? "Sending..." : "Send";
}

async function checkHealth() {
  try {
    const response = await fetch("/health");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    statusDot.classList.add("ok");
    statusDot.classList.remove("error");
    statusText.textContent = "API online";
    modelText.textContent = `${data.provider} · ${data.model}`;

    try {
      const ragResponse = await fetch("/rag/stats");
      if (ragResponse.ok) {
        const ragData = await ragResponse.json();
        modelText.textContent = `${data.provider} · ${data.model} · Qdrant: ${ragData.chunks} chunks`;
      }
    } catch (_) {
      // Qdrant may not be running yet. The chat endpoint can still work.
    }
  } catch (error) {
    statusDot.classList.add("error");
    statusDot.classList.remove("ok");
    statusText.textContent = "API error";
    modelText.textContent = error.message;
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

    state.metadataLoaded = true;
  } catch (error) {
    console.warn("Could not load metadata options", error);
  }
}

function fillSelect(selectEl, options = [], placeholder = "All") {
  selectEl.innerHTML = `<option value="">${escapeHtml(placeholder)}</option>` +
    options.map((option) => `<option value="${escapeHtml(option.value)}">${escapeHtml(option.label)}</option>`).join("");
}

function buildFiltersPayload() {
  const payload = {};

  for (const [key, element] of Object.entries(filters)) {
    const rawValue = element.value.trim();
    if (!rawValue) continue;

    if (key === "year_from" || key === "year_to") {
      payload[key] = Number(rawValue);
    } else {
      payload[key] = rawValue;
    }
  }

  return payload;
}

async function sendRagQuestion(question) {
  const filterPayload = buildFiltersPayload();
  const requestBody = {
    question,
    top_k: Number(topKEl.value),
    candidate_k: Number(candidateKEl.value),
    use_reranker: Boolean(useRerankerEl.checked),
    vector_weight: Number(vectorWeightEl.value),
    metadata_weight: Number(metadataWeightEl.value),
    reranker_weight: Number(rerankerWeightEl.value),
    filters: Object.keys(filterPayload).length > 0 ? filterPayload : null,
  };

  const response = await fetch("/rag/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(requestBody),
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || `HTTP ${response.status}`);
  }

  appendMessage({
    role: "assistant",
    content: data.answer,
    meta: `${data.sources.length} source(s)`,
    sources: data.sources,
    appliedFilters: data.applied_filters,
    retrievalStrategy: data.retrieval_strategy,
  });
}

async function sendNormalChat(question) {
  if (state.chatHistory.length === 0) {
    state.chatHistory.push({ role: "system", content: systemPromptEl.value });
  }

  state.chatHistory.push({ role: "user", content: question });

  const response = await fetch("/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages: state.chatHistory }),
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || `HTTP ${response.status}`);
  }

  state.chatHistory.push({ role: "assistant", content: data.answer });

  appendMessage({
    role: "assistant",
    content: data.answer,
    meta: `${data.provider} · ${data.model}`,
  });
}

composerEl.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (state.isLoading) return;

  const question = inputEl.value.trim();
  if (!question) return;

  appendMessage({ role: "user", content: question, meta: state.mode === "rag" ? "RAG" : "Chat" });
  inputEl.value = "";
  setLoading(true);

  try {
    if (state.mode === "rag") {
      await sendRagQuestion(question);
    } else {
      await sendNormalChat(question);
    }
  } catch (error) {
    appendMessage({
      role: "assistant",
      content: error.message,
      meta: "Error",
      isError: true,
    });
  } finally {
    setLoading(false);
    inputEl.focus();
  }
});

inputEl.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    composerEl.requestSubmit();
  }
});

clearButton.addEventListener("click", clearMessages);

document.querySelectorAll(".mode-button").forEach((button) => {
  button.addEventListener("click", () => {
    clearMessages();
    setMode(button.dataset.mode);
  });
});

setMode("rag");
checkHealth();
loadMetadataOptions();
