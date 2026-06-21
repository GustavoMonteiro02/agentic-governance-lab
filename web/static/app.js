const state = {
  mode: "rag",
  chatHistory: [],
  isLoading: false,
};

const messagesEl = document.getElementById("messages");
const composerEl = document.getElementById("composer");
const inputEl = document.getElementById("questionInput");
const sendButton = document.getElementById("sendButton");
const clearButton = document.getElementById("clearButton");
const topKEl = document.getElementById("topK");
const topKField = document.getElementById("topKField");
const systemPromptEl = document.getElementById("systemPrompt");
const systemPromptField = document.getElementById("systemPromptField");
const messageTemplate = document.getElementById("messageTemplate");
const statusDot = document.getElementById("statusDot");
const statusText = document.getElementById("statusText");
const modelText = document.getElementById("modelText");

function setMode(mode) {
  state.mode = mode;
  document.querySelectorAll(".mode-button").forEach((button) => {
    button.classList.toggle("active", button.dataset.mode === mode);
  });

  const isRag = mode === "rag";
  topKField.classList.toggle("hidden", !isRag);
  systemPromptField.classList.toggle("hidden", isRag);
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
        "What are the main NIST AI RMF functions?",
      ]
    : [
        "Explain AI agents simply.",
        "Give me ideas for an agentic automation portfolio project.",
        "Summarize the difference between RAG and agents.",
      ];

  messagesEl.innerHTML = `
    <div class="empty-state">
      <strong>${state.mode === "rag" ? "RAG mode" : "Normal chat mode"}</strong>
      <p>${state.mode === "rag"
        ? "Ask questions over the indexed AI governance/legal documents. Make sure you already ran the download and ingestion scripts."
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

function appendMessage({ role, content, meta = "", sources = [], isError = false }) {
  const emptyState = messagesEl.querySelector(".empty-state");
  if (emptyState) emptyState.remove();

  const node = messageTemplate.content.firstElementChild.cloneNode(true);
  node.classList.add(role === "user" ? "user" : "assistant");
  if (isError) node.classList.add("error");

  node.querySelector(".message-role").textContent = role === "user" ? "You" : "Assistant";
  node.querySelector(".message-meta").textContent = meta;
  node.querySelector(".message-content").textContent = content;

  const sourcesEl = node.querySelector(".sources");
  if (sources.length === 0) {
    sourcesEl.remove();
  } else {
    sourcesEl.innerHTML = sources.map((source) => `
      <div class="source-card">
        <a href="${source.url}" target="_blank" rel="noreferrer">
          [${source.label}] ${source.title}
        </a>
        <small>Chunk ${source.chunk_index} · score ${Number(source.score).toFixed(4)}</small>
        <p>${escapeHtml(source.preview || "")}</p>
      </div>
    `).join("");
  }

  messagesEl.appendChild(node);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function escapeHtml(value) {
  return value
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

async function sendRagQuestion(question) {
  const response = await fetch("/rag/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      question,
      top_k: Number(topKEl.value),
    }),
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
