const state = {
  mode: "wizard",
  chatHistory: [],
  isLoading: false,
  latestEvalRunId: null,
  sourcesById: {},
  currentConversationId: null,
  conversations: [],
  localMessages: [],
  latestAssistantPayload: null,
  currentWizardSessionId: null,
  authEnabled: false,
  currentUser: null,
  appStarted: false,
  lawGuidance: null,
};

const nativeFetch = window.fetch.bind(window);
function getAuthToken() { return localStorage.getItem("agw_auth_token") || ""; }
function getSelectedRole() { return (state.currentUser && state.currentUser.role) || localStorage.getItem("agw_role") || "admin"; }
function getCurrentUsername() { return (state.currentUser && state.currentUser.username) || localStorage.getItem("agw_username") || "local_demo_user"; }
window.fetch = (input, init = {}) => {
  const headers = new Headers(init.headers || {});
  const token = getAuthToken();
  if (token && !headers.has("Authorization")) headers.set("Authorization", `Bearer ${token}`);
  const apiKey = localStorage.getItem("agw_api_key");
  if (!token && apiKey && !headers.has("X-API-Key")) headers.set("X-API-Key", apiKey);
  if (!headers.has("X-User")) headers.set("X-User", getCurrentUsername());
  if (!token && !headers.has("X-Role")) headers.set("X-Role", getSelectedRole());
  return nativeFetch(input, { ...init, headers });
};

async function apiJson(url, init = {}) {
  const response = await fetch(url, init);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401 && state.authEnabled) showAuthScreen(data.detail || "Login required");
    throw new Error(data.detail || `HTTP ${response.status}`);
  }
  return data;
}

const messagesEl = document.getElementById("messages");
const composerEl = document.getElementById("composer");
const inputEl = document.getElementById("questionInput");
const sendButton = document.getElementById("sendButton");
const clearButton = document.getElementById("clearButton");
const messageTemplate = document.getElementById("messageTemplate");
const statusDot = document.getElementById("statusDot");
const statusText = document.getElementById("statusText");
const modelText = document.getElementById("modelText");
const roleSelectEl = document.getElementById("roleSelect");
const logoutButton = document.getElementById("logoutButton");
const avatarPillEl = document.getElementById("avatarPill");
const appShellEl = document.getElementById("appShell");
const authScreenEl = document.getElementById("authScreen");
const authStatusTextEl = document.getElementById("authStatusText");
const loginFormEl = document.getElementById("loginForm");
const signupFormEl = document.getElementById("signupForm");
const showLoginTabEl = document.getElementById("showLoginTab");
const showSignupTabEl = document.getElementById("showSignupTab");
const loadDemoButton = document.getElementById("loadDemoButton");
const startAssessmentButton = document.getElementById("startAssessmentButton");
const startEvidenceButton = document.getElementById("startEvidenceButton");
const startEvalsButton = document.getElementById("startEvalsButton");

const conversationSelect = document.getElementById("conversationSelect");
const newConversationButton = document.getElementById("newConversationButton");
const refreshConversationsButton = document.getElementById("refreshConversationsButton");
const deleteConversationButton = document.getElementById("deleteConversationButton");
const conversationStatus = document.getElementById("conversationStatus");

const homeControlsEl = document.getElementById("homeControls");
const wizardControlsEl = document.getElementById("wizardControls");
const deploymentControlsEl = document.getElementById("deploymentControls");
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
const performanceScopeEl = document.getElementById("performanceScope");
const performanceLimitEl = document.getElementById("performanceLimit");
const refreshIngestionButton = document.getElementById("refreshIngestionButton");
const runMultiAgentButton = document.getElementById("runMultiAgentButton");
const refreshAuditButton = document.getElementById("refreshAuditButton");
const refreshOpsButton = document.getElementById("refreshOpsButton");
const refreshDashboardButton = document.getElementById("refreshDashboardButton");
const refreshDeploymentButton = document.getElementById("refreshDeploymentButton");
const wizardSessionSelectEl = document.getElementById("wizardSessionSelect");
const refreshWizardButton = document.getElementById("refreshWizardButton");
const createWizardButton = document.getElementById("createWizardButton");
const runWizardButton = document.getElementById("runWizardButton");
const wizardReviewButton = document.getElementById("wizardReviewButton");
const wizardReportButton = document.getElementById("wizardReportButton");
const wizardFinalizeButton = document.getElementById("wizardFinalizeButton");
const recommendLawsButton = document.getElementById("recommendLawsButton");
const wizardLawModeEl = document.getElementById("wizardLawMode");
const wizardUseMultiAgentEl = document.getElementById("wizardUseMultiAgent");
const lawGuidancePreviewEl = document.getElementById("lawGuidancePreview");
const loadDemoFromDashboardButton = document.getElementById("loadDemoFromDashboardButton");
const runDbMigrationButton = document.getElementById("runDbMigrationButton");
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
const automationControlsEl = document.getElementById("automationControls");
const toolsControlsEl = document.getElementById("toolsControls");
const lifecycleControlsEl = document.getElementById("lifecycleControls");
const otelControlsEl = document.getElementById("otelControls");
const redteamControlsEl = document.getElementById("redteamControls");
const portfolioControlsEl = document.getElementById("portfolioControls");
const backofficeControlsEl = document.getElementById("backofficeControls");
const createAutomationButton = document.getElementById("createAutomationButton");
const refreshAutomationButton = document.getElementById("refreshAutomationButton");
const automationTypeEl = document.getElementById("automationType");
const automationPayloadEl = document.getElementById("automationPayload");
const automationRequiresApprovalEl = document.getElementById("automationRequiresApproval");
const refreshToolsButton = document.getElementById("refreshToolsButton");
const toolCategoryEl = document.getElementById("toolCategory");
const toolsEnabledOnlyEl = document.getElementById("toolsEnabledOnly");
const refreshLifecycleButton = document.getElementById("refreshLifecycleButton");
const updateLifecycleButton = document.getElementById("updateLifecycleButton");
const reindexPlanButton = document.getElementById("reindexPlanButton");
const lifecycleSourceIdEl = document.getElementById("lifecycleSourceId");
const lifecycleStatusEl = document.getElementById("lifecycleStatus");
const lifecycleNotesEl = document.getElementById("lifecycleNotes");
const refreshOtelButton = document.getElementById("refreshOtelButton");
const loadOtelTraceButton = document.getElementById("loadOtelTraceButton");
const otelTraceIdEl = document.getElementById("otelTraceId");
const loadRedteamCasesButton = document.getElementById("loadRedteamCasesButton");
const runRedteamButton = document.getElementById("runRedteamButton");
const loadPortfolioTourButton = document.getElementById("loadPortfolioTourButton");
const loadPortfolioCaseButton = document.getElementById("loadPortfolioCaseButton");
const refreshBackofficeButton = document.getElementById("refreshBackofficeButton");
const createBackofficeUserButton = document.getElementById("createBackofficeUserButton");
const determinismAuditButton = document.getElementById("determinismAuditButton");
const costSummaryButton = document.getElementById("costSummaryButton");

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
const pageTitleEl = document.getElementById("pageTitle");
const pageSubtitleEl = document.getElementById("pageSubtitle");
const pageIconEl = document.getElementById("pageIcon");


function setAuthStatus(message = "", isError = false) {
  if (!authStatusTextEl) return;
  authStatusTextEl.textContent = message;
  authStatusTextEl.style.color = isError ? "var(--danger)" : "var(--muted)";
}

function showAuthScreen(message = "") {
  document.body.classList.add("auth-required");
  document.body.classList.remove("authenticated");
  if (authScreenEl) authScreenEl.classList.remove("hidden");
  if (appShellEl) appShellEl.classList.add("hidden");
  setAuthStatus(message, Boolean(message));
}

function showAppShell() {
  document.body.classList.remove("auth-required");
  document.body.classList.add("authenticated");
  if (authScreenEl) authScreenEl.classList.add("hidden");
  if (appShellEl) appShellEl.classList.remove("hidden");
}

function setAuthTab(tab) {
  const signup = tab === "signup";
  if (loginFormEl) loginFormEl.classList.toggle("hidden", signup);
  if (signupFormEl) signupFormEl.classList.toggle("hidden", !signup);
  if (showLoginTabEl) showLoginTabEl.classList.toggle("active", !signup);
  if (showSignupTabEl) showSignupTabEl.classList.toggle("active", signup);
  setAuthStatus("");
}

function setCurrentUser(user) {
  state.currentUser = user || null;
  if (user) {
    localStorage.setItem("agw_username", user.username || "");
    localStorage.setItem("agw_role", user.role || "viewer");
  }
  if (roleSelectEl && user) {
    roleSelectEl.value = user.role || "viewer";
    roleSelectEl.disabled = Boolean(state.authEnabled);
  }
  if (avatarPillEl && user) {
    const label = (user.display_name || user.username || "U").trim();
    avatarPillEl.textContent = label.split(/\s+/).map((part) => part[0]).join("").slice(0, 2).toUpperCase();
    avatarPillEl.title = `${user.username} · ${user.role}`;
  }
  applyRoleToUi(user?.role || getSelectedRole());
}

async function handleAuthSuccess(data) {
  localStorage.setItem("agw_auth_token", data.access_token || "");
  setCurrentUser(data.user || {});
  showAppShell();
  startAppOnce();
}

async function submitLogin(event) {
  event.preventDefault();
  setAuthStatus("Signing in...");
  const payload = {
    username: document.getElementById("loginUsername")?.value || "",
    password: document.getElementById("loginPassword")?.value || "",
  };
  try {
    const data = await apiJson("/auth/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    await handleAuthSuccess(data);
  } catch (error) {
    setAuthStatus(error.message, true);
  }
}

async function submitSignup(event) {
  event.preventDefault();
  setAuthStatus("Creating account...");
  const payload = {
    username: document.getElementById("signupUsername")?.value || "",
    display_name: document.getElementById("signupDisplayName")?.value || "",
    email: document.getElementById("signupEmail")?.value || "",
    password: document.getElementById("signupPassword")?.value || "",
  };
  try {
    const data = await apiJson("/auth/signup", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    await handleAuthSuccess(data);
  } catch (error) {
    setAuthStatus(error.message, true);
  }
}

async function logout() {
  try { await fetch("/auth/logout", { method: "POST" }); } catch (_) {}
  localStorage.removeItem("agw_auth_token");
  state.currentUser = null;
  state.appStarted = false;
  showAuthScreen("Logged out.");
}

function startAppOnce() {
  if (state.appStarted) return;
  state.appStarted = true;
  setMode("wizard");
  checkHealth();
  loadMetadataOptions();
  initConversations();
}

async function initAuthFlow() {
  const status = await nativeFetch("/auth/status").then((response) => response.json()).catch(() => ({ auth_enabled: false }));
  state.authEnabled = Boolean(status.auth_enabled);
  if (!state.authEnabled) {
    showAppShell();
    const localUser = { username: getCurrentUsername(), role: getSelectedRole(), display_name: "Local User" };
    setCurrentUser(localUser);
    startAppOnce();
    return;
  }
  const token = getAuthToken();
  if (!token) {
    showAuthScreen(status.password_users === 0 ? "Create the first admin account to start." : "Login required.");
    return;
  }
  try {
    const data = await apiJson("/auth/me");
    setCurrentUser(data.user || { username: data.username, role: data.role });
    showAppShell();
    startAppOnce();
  } catch (error) {
    localStorage.removeItem("agw_auth_token");
    showAuthScreen(error.message || "Login required.");
  }
}

const modeMeta = {
  wizard: { icon: "◎", title: "Assessment Wizard", subtitle: "Main workflow: describe the AI system, auto-recommend legal sources, optionally run multi-agent review, verify evidence, review and report." },
  agent: { icon: "◇", title: "Agent Workbench", subtitle: "Analyze AI systems with grounded evidence, guardrails, tools, traces, reviews, and structured outputs." },
  rag: { icon: "⌕", title: "RAG Chat", subtitle: "Ask governance and AI-law questions using Qdrant hybrid retrieval, reranking, citations, and groundedness checks." },
  upload: { icon: "⇧", title: "Upload Documents", subtitle: "Add PDFs, HTML, TXT, or Markdown files with rich metadata and index them into Qdrant." },
  traces: { icon: "∿", title: "Trace Explorer", subtitle: "Inspect every agent step, tool call, guardrail warning, retrieval decision, and generated output." },
  evals: { icon: "★", title: "Evaluations", subtitle: "Run quality checks, compare expected sources, inspect failures, and export evaluation results." },
  projects: { icon: "◫", title: "AI System Profiles", subtitle: "Persist AI-system context so analyses become case-based instead of isolated chats." },
  reviews: { icon: "✓", title: "Human Review", subtitle: "Approve, reject, request changes, and finalize governance assessments with auditability." },
  reports: { icon: "☷", title: "Reports", subtitle: "Generate downloadable governance reports from grounded agent responses and reviews." },
  prompts: { icon: "¶", title: "Prompt Versions", subtitle: "Manage prompt and policy versions used by agents, RAG answers, and evaluation runs." },
  performance: { icon: "↗", title: "Performance", subtitle: "Monitor agent latency, trace volume, evaluation quality, retrieval success, and groundedness." },
  ingestion: { icon: "▤", title: "Ingestion Jobs", subtitle: "Track document extraction, chunking, embedding, indexing progress, and failures." },
  audit: { icon: "◷", title: "Audit Log", subtitle: "Review append-only compliance events across reviews, reports, prompts, ingestion, and experiments." },
  ops: { icon: "≋", title: "Ops Readiness", subtitle: "Check deployment health, CI/CD gates, Docker services, role settings, and operational status." },
  deployment: { icon: "⬢", title: "Production Deployment", subtitle: "Production-grade Docker Compose, readiness checks, env validation, deployment commands and release checklist." },
  dashboard: { icon: "▦", title: "Dashboard", subtitle: "Executive product overview for demos, portfolio walkthroughs, and system status." },
  evidence: { icon: "▣", title: "Evidence Explorer", subtitle: "Inspect indexed documents, chunks, metadata, source quality, and retrieval behavior." },
  experiments: { icon: "⚗", title: "Experiment Lab", subtitle: "Compare retrieval strategies, reranking settings, groundedness, latency, and source hits." },
  security: { icon: "盾", title: "Security", subtitle: "Validate safe configuration, redact secrets, inspect auth mode, and check missing environment variables." },
  lifecycle: { icon: "◬", title: "Document Lifecycle", subtitle: "Manage document status, versions, deprecation and reindex recommendations for governance-grade RAG." },
  otel: { icon: "⧉", title: "OpenTelemetry Spans", subtitle: "Inspect trace spans for retrieval, LLM calls, tools, guardrails, reviews and evaluation." },
  redteam: { icon: "⚠", title: "Red-Team Lab", subtitle: "Test prompt injection, sensitive data leakage, tool misuse and unsafe legal/compliance behavior." },
  backoffice: { icon: "⚙", title: "Backoffice", subtitle: "Manage users, roles, permissions, deterministic controls, quality gates and estimated AI costs." },
};

function updatePageHeader(mode) {
  const meta = modeMeta[mode] || modeMeta.wizard;
  if (pageTitleEl) pageTitleEl.textContent = meta.title;
  if (pageSubtitleEl) pageSubtitleEl.textContent = meta.subtitle;
  if (pageIconEl) pageIconEl.textContent = meta.icon;
  document.body.dataset.mode = mode;
  updateFlowGuide(mode);
}

function updateFlowGuide(mode) {
  document.querySelectorAll("[data-flow-step]").forEach((item) => {
    item.classList.toggle("active", item.dataset.flowStep === mode);
  });
}

function shouldShowComposer(mode) {
  return mode === "agent" || mode === "rag";
}

function renderFlowContext(mode) {
  const flow = {
    wizard: { step: "1", title: "Assessment Wizard", next: "Describe the AI system. If the user does not know the law, click Recommend sources and keep law selection on auto.", action: "Fill the profile, optionally enable multi-agent review, then create and run the wizard." },
    upload: { step: "2", title: "Documents", next: "Upload internal policies, PDFs, HTML, TXT or Markdown. Indexed documents become searchable evidence.", action: "Choose a file, add metadata, then click Upload & index." },
    evidence: { step: "3", title: "Evidence", next: "Inspect what the RAG system can actually cite before trusting any report.", action: "Use List documents or Search evidence from the left panel." },
    reviews: { step: "4", title: "Human Review", next: "Approve, reject or request changes before a report can be finalized.", action: "Refresh reviews or create one from the latest assessment output." },
    reports: { step: "5", title: "Report", next: "Generate an audit-ready report only after evidence and review checks are complete.", action: "Create or refresh reports and inspect the quality gate before finalization." },
    audit: { step: "6", title: "Audit", next: "Confirm who created sessions, ran assessments, approved reviews and finalized reports.", action: "Open Audit Log to inspect the governance history." },
  };
  const item = flow[mode] || { step: "•", title: modeMeta[mode]?.title || "Workbench", next: modeMeta[mode]?.subtitle || "Operational page.", action: "Use the controls on the left. Results appear here." };
  messagesEl.innerHTML = `
    <div class="flow-output-card">
      <div class="flow-output-step">Step ${escapeHtml(item.step)}</div>
      <h2>${escapeHtml(item.title)}</h2>
      <p>${escapeHtml(item.next)}</p>
      <div class="flow-output-action">${escapeHtml(item.action)}</div>
    </div>`;
}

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
  if (mode === "chat" || mode === "portfolio" || mode === "home" || mode === "automation" || mode === "tools" || mode === "multiagent") mode = "wizard";
  state.mode = mode;
  updatePageHeader(mode);
  
async function loadBackoffice() {
  try {
    const [usersData, rolesData] = await Promise.all([
      apiJson("/backoffice/users"),
      apiJson("/backoffice/roles"),
    ]);
    const users = usersData.users || [];
    const roles = rolesData.roles || {};
    const roleCards = Object.entries(roles).map(([role, perms]) => `
      <article class="trace-card">
        <div class="trace-card-head"><strong>${escapeHtml(role)}</strong><span class="status-badge">${(perms || []).length} permissions</span></div>
        <p>${(perms || []).slice(0, 10).map(escapeHtml).join(", ")}${(perms || []).length > 10 ? "…" : ""}</p>
      </article>`).join("");
    const rows = users.map((u) => `
      <tr>
        <td>${escapeHtml(u.username || "")}</td>
        <td>${escapeHtml(u.display_name || "")}</td>
        <td>${escapeHtml(u.email || "")}</td>
        <td><select class="inline-role-select" data-username="${escapeHtml(u.username || "")}">${["admin","analyst","reviewer","viewer"].map((r) => `<option value="${r}" ${u.role === r ? "selected" : ""}>${r}</option>`).join("")}</select></td>
        <td>${escapeHtml(u.status || "active")}</td>
        <td><button class="secondary small-button backoffice-apply-role" data-username="${escapeHtml(u.username || "")}">Apply</button></td>
      </tr>`).join("");
    messagesEl.innerHTML = `
      <div class="dashboard-grid compact">
        <article class="kpi-card"><span>Total users</span><strong>${escapeHtml(String(usersData.total_users || users.length))}</strong><small>Backoffice directory</small></article>
        <article class="kpi-card"><span>Admin users</span><strong>${escapeHtml(String((usersData.role_counts || {}).admin || 0))}</strong><small>Full permissions</small></article>
        <article class="kpi-card"><span>Auth mode</span><strong>${rolesData.auth_enabled ? "Session login" : "Local"}</strong><small>Backend-enforced RBAC</small></article>
      </div>
      <article class="message"><div class="message-header"><strong>User management</strong><small>role changes are audited</small></div><div class="message-content"><div class="table-wrap"><table><thead><tr><th>Username</th><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th>Action</th></tr></thead><tbody>${rows}</tbody></table></div></div></article>
      <h3>Role permissions</h3><div class="trace-grid">${roleCards}</div>`;
  } catch (error) {
    messagesEl.innerHTML = `<div class="empty-state"><strong>Backoffice error</strong><p>${escapeHtml(error.message)}</p></div>`;
  }
}

async function createBackofficeUserFromForm() {
  const payload = {
    username: document.getElementById("backofficeUsername")?.value || "",
    display_name: document.getElementById("backofficeDisplayName")?.value || "",
    email: document.getElementById("backofficeEmail")?.value || "",
    role: document.getElementById("backofficeRole")?.value || "viewer",
    status: document.getElementById("backofficeStatus")?.value || "active",
  };
  const password = document.getElementById("backofficePassword")?.value || "";
  if (password) payload.password = password;
  await apiJson("/backoffice/users", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  await loadBackoffice();
}

async function runDeterminismAudit() {
  const data = await apiJson("/backoffice/determinism-audit");
  messagesEl.innerHTML = `<article class="message"><div class="message-header"><strong>Deterministic control audit</strong><small>AI vs rule boundary</small></div><div class="message-content"><p>${escapeHtml(data.summary || "")}</p><div class="trace-grid">${(data.checks || []).map((c) => `<article class="trace-card"><div class="trace-card-head"><strong>${escapeHtml(c.area)}</strong><span class="status-badge">${escapeHtml(c.status)}</span></div><p><b>${escapeHtml(c.type)}</b> — ${escapeHtml(c.reason)}</p></article>`).join("")}</div><p class="helper-text">${escapeHtml(data.recommendation || "")}</p></div></article>`;
}

async function loadCostSummary() {
  const data = await apiJson("/costs/summary?limit=300");
  const summary = data.summary || {};
  const rows = (data.runs || []).map((r) => `<tr><td>${escapeHtml(r.run_type || "")}</td><td>${escapeHtml(r.run_id || "")}</td><td>${escapeHtml(String(r.duration_ms || ""))}</td><td>${escapeHtml(String(r.estimated_input_tokens || 0))}</td><td>${escapeHtml(String(r.estimated_output_tokens || 0))}</td><td>$${escapeHtml(String(r.estimated_cost_usd || 0))}</td></tr>`).join("");
  messagesEl.innerHTML = `
    <div class="dashboard-grid compact">
      <article class="kpi-card"><span>Runs</span><strong>${escapeHtml(String(summary.runs || 0))}</strong><small>Trace sample</small></article>
      <article class="kpi-card"><span>Estimated tokens</span><strong>${escapeHtml(String((summary.estimated_input_tokens || 0) + (summary.estimated_output_tokens || 0)))}</strong><small>input + output</small></article>
      <article class="kpi-card"><span>Estimated cost</span><strong>$${escapeHtml(String(summary.estimated_cost_usd || 0))}</strong><small>configurable estimate</small></article>
    </div>
    <article class="message"><div class="message-header"><strong>Cost and token estimates</strong><small>${escapeHtml((summary.pricing || {}).note || "")}</small></div><div class="message-content"><div class="table-wrap"><table><thead><tr><th>Type</th><th>Run ID</th><th>Latency ms</th><th>Input tok</th><th>Output tok</th><th>Cost</th></tr></thead><tbody>${rows}</tbody></table></div></div></article>`;
}


document.querySelectorAll(".mode-button").forEach((button) => button.classList.toggle("active", button.dataset.mode === mode));
  if (homeControlsEl) homeControlsEl.classList.toggle("hidden", mode !== "home");
  if (wizardControlsEl) wizardControlsEl.classList.toggle("hidden", mode !== "wizard");
  if (deploymentControlsEl) deploymentControlsEl.classList.toggle("hidden", mode !== "deployment");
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
  if (automationControlsEl) automationControlsEl.classList.toggle("hidden", mode !== "automation");
  if (toolsControlsEl) toolsControlsEl.classList.toggle("hidden", mode !== "tools");
  if (lifecycleControlsEl) lifecycleControlsEl.classList.toggle("hidden", mode !== "lifecycle");
  if (otelControlsEl) otelControlsEl.classList.toggle("hidden", mode !== "otel");
  if (redteamControlsEl) redteamControlsEl.classList.toggle("hidden", mode !== "redteam");
  if (portfolioControlsEl) portfolioControlsEl.classList.toggle("hidden", mode !== "portfolio");
  if (backofficeControlsEl) backofficeControlsEl.classList.toggle("hidden", mode !== "backoffice");
  const composerVisible = shouldShowComposer(mode);
  composerEl.classList.toggle("hidden", !composerVisible);
  if (mode === "agent") inputEl.placeholder = "Optional: ask what you want the agent to analyse. The system description above is the main input.";
  else if (mode === "rag") inputEl.placeholder = "Ask something like: What practices are prohibited under the EU AI Act?";
  else inputEl.placeholder = "";

  if (mode === "wizard") loadWizardSessions();
  else if (mode === "deployment") loadDeploymentReadiness();
  else if (mode === "traces") loadTraces();
  else if (mode === "evals") loadEvaluationDashboard();
  else if (mode === "projects") loadProjects();
  else if (mode === "reviews") loadReviews();
  else if (mode === "reports") loadReports();
  else if (mode === "prompts") loadPrompts();
  else if (mode === "performance") loadPerformance();
  else if (mode === "ingestion") loadIngestionJobs();
  else if (mode === "audit") loadAuditLog();
  else if (mode === "ops") loadOpsStatus();
  else if (mode === "dashboard") loadDashboard();
  else if (mode === "evidence") loadEvidenceDocuments();
  else if (mode === "experiments") loadExperiments();
  else if (mode === "security") loadSecurityConfig();
  else if (mode === "backoffice") loadBackoffice();
  else if (mode === "agent" || mode === "rag") renderConversationMessages();
  else renderFlowContext(mode);
}

function renderEmptyState() {
  const contentByMode = {
    home: {
      title: "Portfolio demo launcher",
      text: "This landing page turns the many platform modules into one coherent product journey: load demo data, run governance assessment, inspect evidence, review claims, export report and check observability.",
      examples: ["Click Load demo workspace.", "Open Dashboard, Agent Workbench, Evidence Explorer and Evaluations in sequence."],
    },
    wizard: {
      title: "Guided assessment wizard",
      text: "Use one coherent workflow from AI-system description through grounded analysis, evidence verification, human review, report export and audit-ready completion.",
      examples: ["Fill the profile fields, then click Create wizard.", "Run assessment, create review, generate report, then finalize the session."],
    },
    deployment: {
      title: "Production deployment",
      text: "Validate Docker services, API readiness, Qdrant, database, auth mode, safe config and release commands before deploying.",
      examples: ["Run make prod-up locally.", "Run make prod-check and make prod-eval-gate before publishing."],
    },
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
      examples: ["After upload, go to Evidence or the Wizard and use the uploaded source as evidence."],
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

function renderLandingPage() {
  messagesEl.innerHTML = `
    <div class="landing-grid">
      <article class="landing-card hero-card"><span class="kicker">Portfolio-ready workflow</span><h2>AI Governance Agent Workbench</h2><p>Demonstrate RAG, Qdrant, agent orchestration, citations, human review, evaluations, traces, security and deployment readiness as one product journey.</p><div class="quick-actions"><button class="primary inline-action" data-target-mode="wizard">Open wizard</button><button class="secondary inline-action" data-target-mode="evidence">Inspect evidence</button><button class="secondary inline-action" data-target-mode="evals">Run evals</button></div></article>
      <article class="landing-card"><strong>1. Create or load an AI system</strong><p>Use Projects or the demo workspace to create realistic case-management context.</p></article>
      <article class="landing-card"><strong>2. Guided wizard</strong><p>The Assessment Wizard connects project memory, scope, agent analysis, evidence, review and report.</p></article>
      <article class="landing-card"><strong>3. Verify sources and claims</strong><p>Evidence Explorer and groundedness checks make the RAG pipeline explainable.</p></article>
      <article class="landing-card"><strong>4. Review, report and audit</strong><p>Human review, reports, audit logs and traces show enterprise governance readiness.</p></article>
    </div>`;
}

async function loadDemoWorkspace() {
  messagesEl.innerHTML = `<div class="loading-card"><span class="loader-dot"></span><div><strong>Loading demo workspace...</strong><p>Creating projects, traces, reviews, reports, chats and audit events.</p></div></div>`;
  const response = await fetch("/demo/workspace", { method: "POST" });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  await loadConversations();
  messagesEl.innerHTML = `<div class="message assistant"><div class="message-header"><strong>Demo workspace loaded</strong><small>portfolio seed data</small></div><div class="message-content"><p>Created demo records for projects, reviews, reports, traces, saved chats and audit events.</p><pre>${escapeHtml(JSON.stringify(data.created || {}, null, 2))}</pre></div></div>`;
}

async function migrateDatabaseFromUi() {
  messagesEl.innerHTML = `<div class="loading-card"><span class="loader-dot"></span><div><strong>Running database migration...</strong><p>Applying Alembic migrations to PostgreSQL/SQLite.</p></div></div>`;
  const response = await fetch("/db/migrate", { method: "POST" });
  const data = await response.json();
  messagesEl.innerHTML = renderJsonPanel("Database migration", data);
}

function clearMessages() {
  if (state.mode === "wizard") return loadWizardSessions();
  if (state.mode === "deployment") return loadDeploymentReadiness();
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
  const visible = state.localMessages || [];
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
      : mode === "chat"
        ? ["Call Gemini", "Generate answer"]
        : ["Read current page", "Call contextual page copilot", "Return practical guidance"];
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
  appendMessage({ role: "assistant", content: data.answer, meta: `risk: ${data.assessment.risk_level} · confidence: ${data.assessment.confidence}`, mode: "home", sources: data.sources, retrievalStrategy: data.retrieval_strategy, guardrails: data.guardrails, humanReview: data.human_review, toolCalls: data.tool_calls, runSteps: data.run_steps, traceId: data.trace_id, grounding: data.grounding, assessment: data.assessment });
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

async function sendPageAssistantQuestion(question) {
  const page = modeMeta[state.mode] || modeMeta.agent;
  const system = `You are the contextual page copilot for the AI Governance Agent Workbench. The user is currently on the "${page.title}" page. Explain how this page works, help debug visible errors, suggest the next test action, and connect the answer to the project architecture. Be practical and concise. If the user asks for an operation that must be done through a button or endpoint, tell them exactly what to click or which endpoint/command to use. Do not pretend to execute UI actions.`;
  const response = await fetch("/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages: [{ role: "system", content: system }, { role: "user", content: question }] }),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  appendMessage({ role: "assistant", content: data.answer, meta: `${page.title} copilot · ${data.model}`, mode: state.mode, traceId: data.trace_id });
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
        <span class="metric"><strong>${escapeHtml(String(summary.retrieval?.precision_at_k ?? "n/a"))}</strong><small>precision@k</small></span>
        <span class="metric"><strong>${escapeHtml(String(summary.retrieval?.recall_at_k ?? "n/a"))}</strong><small>recall@k</small></span>
        <span class="metric"><strong>${escapeHtml(String(summary.retrieval?.mrr ?? "n/a"))}</strong><small>MRR</small></span>
        <span class="metric"><strong>${escapeHtml(String(summary.retrieval?.ndcg_at_k ?? "n/a"))}</strong><small>nDCG@k</small></span>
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
  messagesEl.innerHTML = `<div class="loading-card"><span class="loader-dot"></span><div><strong>Loading performance dashboard...</strong><p>Aggregating traces, latency and run quality signals.</p></div></div>`;
  try {
    const scope = performanceScopeEl?.value || "all";
    const limit = performanceLimitEl?.value || "200";
    const params = new URLSearchParams({ limit, scope });
    if (scope === "conversation" && state.currentConversationId) params.set("conversation_id", state.currentConversationId);
    const response = await fetch(`/performance/summary?${params.toString()}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);

    const scopeLabel = data.scope_label || (scope === "conversation" ? "Current conversation" : "All project traces");
    const byTypeEntries = Object.entries(data.by_type || {}).sort((a, b) => (b[1].count || 0) - (a[1].count || 0));
    const totalTraces = Number(data.completed_count || 0);
    const avgLatency = Number(data.avg_duration_ms || 0);
    const maxAvg = Math.max(1, ...byTypeEntries.map(([, item]) => Number(item.avg_duration_ms || 0)));
    const maxCount = Math.max(1, ...byTypeEntries.map(([, item]) => Number(item.count || 0)));

    const typeCards = byTypeEntries.slice(0, 8).map(([type, item]) => {
      const countWidth = Math.max(5, Math.round((Number(item.count || 0) / maxCount) * 100));
      const latencyWidth = Math.max(5, Math.round((Number(item.avg_duration_ms || 0) / maxAvg) * 100));
      return `<article class="run-type-card">
        <div class="run-type-head"><strong>${escapeHtml(type)}</strong><span>${escapeHtml(String(item.count || 0))} runs</span></div>
        <div class="mini-bar"><span style="width:${countWidth}%"></span></div>
        <div class="run-type-meta"><span>Avg ${escapeHtml(String(item.avg_duration_ms || 0))}ms</span><span>Max ${escapeHtml(String(item.max_duration_ms || 0))}ms</span></div>
        <div class="mini-bar latency"><span style="width:${latencyWidth}%"></span></div>
      </article>`;
    }).join("");

    const slowest = (data.slowest_runs || []).slice(0, 6).map((trace) => {
      const ms = Number(trace.duration_ms || 0);
      const severity = ms > avgLatency * 1.8 ? "danger" : ms > avgLatency * 1.2 ? "warning" : "ok";
      return `<article class="recent-run-card ${severity}">
        <div class="run-status-icon">${severity === "danger" ? "×" : severity === "warning" ? "!" : "✓"}</div>
        <div class="recent-run-main"><strong>${escapeHtml(trace.type_label || trace.run_type || "Run")}</strong><small>${escapeHtml(trace.input_preview || "No input preview")}</small></div>
        <div class="recent-run-side"><span>${escapeHtml(String(ms))}ms</span><button class="ghost-button open-trace-button" data-run-id="${escapeHtml(trace.run_id)}" type="button">Open</button></div>
      </article>`;
    }).join("");

    messagesEl.innerHTML = `
      <section class="performance-dashboard">
        <div class="scope-banner"><strong>${escapeHtml(scopeLabel)}</strong><span>${escapeHtml(data.note || "Aggregated from trace records.")}</span></div>
        <div class="kpi-grid professional">
          <article class="kpi-card accent-blue"><span class="kpi-icon">↗</span><small>Average latency</small><strong>${escapeHtml(String(avgLatency))}ms</strong><em>across completed traces</em></article>
          <article class="kpi-card accent-cyan"><span class="kpi-icon">∿</span><small>Total traces</small><strong>${escapeHtml(String(totalTraces))}</strong><em>local trace records</em></article>
          <article class="kpi-card accent-green"><span class="kpi-icon">✓</span><small>Run types</small><strong>${escapeHtml(String(byTypeEntries.length))}</strong><em>observed workflows</em></article>
          <article class="kpi-card accent-purple"><span class="kpi-icon">★</span><small>Slowest tracked</small><strong>${escapeHtml(String((data.slowest_runs || []).length))}</strong><em>debug candidates</em></article>
        </div>

        <div class="dashboard-grid-2">
          <section class="analytics-panel wide-panel">
            <div class="panel-title-row"><div><h3>Latency by workflow</h3><p>Average and max duration grouped by trace type.</p></div><span class="pill">${escapeHtml(String(totalTraces))} completed</span></div>
            <div class="run-type-grid">${typeCards || `<p class="muted">No completed traces yet. Run RAG or Agent workflows first.</p>`}</div>
          </section>

          <section class="analytics-panel recent-panel">
            <div class="panel-title-row"><div><h3>Slowest runs</h3><p>Open traces to inspect bottlenecks.</p></div></div>
            <div class="recent-run-list">${slowest || `<p class="muted">No slow runs found yet.</p>`}</div>
          </section>
        </div>

        <section class="analytics-panel">
          <div class="panel-title-row"><div><h3>Operational note</h3><p>${escapeHtml(data.note || "Performance is estimated from locally stored traces.")}</p></div></div>
          <div class="ops-callout"><strong>How to use this:</strong><span>Run the same questions with different retrieval configs, then compare latency, source quality, groundedness, and trace details.</span></div>
        </section>
      </section>`;
    bindTraceButtons();
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Error loading performance</strong><p>${escapeHtml(error.message)}</p></div>`; }
}


async function loadIngestionJobs() {
  messagesEl.innerHTML = `<div class="loading-card"><span class="loader-dot"></span><div><strong>Loading ingestion jobs...</strong><p>Checking asynchronous document ingestion status.</p></div></div>`;
  try {
    const response = await fetch("/ingestion/jobs?limit=50");
    const jobs = await response.json();
    if (!response.ok) throw new Error(jobs.detail || `HTTP ${response.status}`);
    const jobCards = (jobs || []).map((job) => {
      const status = String(job.status || "unknown");
      const progress = job.progress || {};
      const pct = Number(progress.percent ?? progress.percentage ?? 0);
      return `<article class="trace-card job-card ${escapeHtml(status)}">
        <div class="trace-card-head"><strong>${escapeHtml(job.payload?.title || job.title || job.job_id)}</strong><span>${escapeHtml(status)}</span></div>
        <p>${escapeHtml(job.payload?.filename || "Uploaded document")} · ${escapeHtml(job.job_id || "")}</p>
        <div class="progress-track"><span style="width:${Math.max(0, Math.min(100, pct))}%"></span></div>
        <div class="filter-tags"><span>${escapeHtml(String(pct))}%</span><span>${escapeHtml(progress.step || job.current_step || "queued")}</span><span>${escapeHtml(job.created_at_iso || "")}</span></div>
        ${job.error ? `<pre>${escapeHtml(job.error)}</pre>` : ""}
      </article>`;
    }).join("");
    messagesEl.innerHTML = `
      <section class="section-dashboard">
        <div class="scope-banner"><strong>Ingestion jobs</strong><span>Use this page to inspect job failures, status fields, and next commands.</span></div>
        ${jobCards ? `<div class="trace-grid">${jobCards}</div>` : `<div class="empty-state"><strong>No ingestion jobs yet</strong><p>Use /documents/upload-job in API docs, or use Upload Docs for synchronous indexing.</p></div>`}
      </section>`;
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
  messagesEl.innerHTML = `<div class="loading-card"><span class="loader-dot"></span><div><strong>Checking ops readiness...</strong><p>Validating API, Qdrant, RAG chunks, auth and roles.</p></div></div>`;
  try {
    const [readyRes, rolesRes] = await Promise.all([fetch("/deployment/readiness"), fetch("/auth/roles")]);
    const ready = await readyRes.json(); const roles = await rolesRes.json();
    if (!readyRes.ok) throw new Error(ready.detail || `HTTP ${readyRes.status}`);
    const services = [
      ["API", ready.api, "FastAPI application"],
      ["Qdrant", ready.qdrant, ready.qdrant_url || "Vector database"],
      ["RAG chunks", ready.rag_chunks, "Indexed document chunks"],
      ["Auth", ready.auth_enabled ? "enabled" : "disabled", "Local development mode"],
    ];
    const cards = services.map(([name, value, hint]) => {
      const ok = String(value).toLowerCase() === "ok" || Number(value) > 0 || value === "disabled";
      return `<article class="ops-service-card ${ok ? "ok" : "warning"}"><div><strong>${escapeHtml(name)}</strong><p>${escapeHtml(String(hint))}</p></div><span>${escapeHtml(String(value))}</span></article>`;
    }).join("");
    messagesEl.innerHTML = `<section class="section-dashboard"><div class="scope-banner"><strong>${ready.ready ? "Deployment ready" : "Deployment needs attention"}</strong><span>${escapeHtml(ready.qdrant_hint || "Use docker compose ps and scripts/check_qdrant.py for diagnostics.")}</span></div><div class="ops-grid">${cards}</div><div class="eval-detail"><h3>Roles</h3><pre>${escapeHtml(JSON.stringify(roles, null, 2))}</pre><h3>Raw readiness payload</h3><pre>${escapeHtml(JSON.stringify(ready, null, 2))}</pre></div></section>`;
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



function collectWizardProfile() {
  return {
    name: document.getElementById("wizardName")?.value || "Untitled AI system",
    purpose: document.getElementById("wizardPurpose")?.value || "",
    description: document.getElementById("wizardDescription")?.value || "",
    owner: document.getElementById("wizardOwner")?.value || "",
    users: document.getElementById("wizardUsers")?.value || "",
    data_categories: document.getElementById("wizardDataCategories")?.value || "",
    deployment_context: document.getElementById("wizardDeploymentContext")?.value || "",
    risk_notes: document.getElementById("wizardRiskNotes")?.value || "",
    question: document.getElementById("wizardQuestion")?.value || "",
  };
}

function renderLawGuidance(guidance) {
  if (!lawGuidancePreviewEl) return;
  if (!guidance) {
    lawGuidancePreviewEl.innerHTML = `<span>Recommended legal scope</span><p class="helper-text">Leave law selection on auto if the user does not know which laws apply. The system will recommend likely sources from the AI system description and keep retrieval broad to avoid excluding relevant evidence.</p>`;
    return;
  }
  const sources = (guidance.recommended_sources || []).map((source) => `<span class="source-chip"><strong>${escapeHtml(source.title || source.source_id)}</strong><small>${escapeHtml(source.reason || "")}</small></span>`).join("");
  const signals = (guidance.risk_signals || []).map((signal) => `<li>${escapeHtml(signal)}</li>`).join("");
  const missing = (guidance.missing_inputs || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("");
  lawGuidancePreviewEl.innerHTML = `
    <span>Recommended legal scope</span>
    <div class="law-guidance-card">
      <p>${escapeHtml(guidance.explanation || "Recommended scope generated from the AI system description.")}</p>
      <div class="source-chip-list">${sources || "<em>No sources recommended yet.</em>"}</div>
      ${signals ? `<strong>Detected signals</strong><ul>${signals}</ul>` : ""}
      ${missing ? `<strong>Inputs to clarify later</strong><ul>${missing}</ul>` : ""}
      <p class="helper-text">This is not legal advice. It only chooses a retrieval/evidence scope for the assessment.</p>
    </div>`;
}

async function recommendWizardLaws() {
  const profile = collectWizardProfile();
  if (lawGuidancePreviewEl) lawGuidancePreviewEl.innerHTML = `<span>Recommended legal scope</span><p class="helper-text">Analyzing AI-system context and recommending sources...</p>`;
  const guidance = await apiJson("/wizard/legal-guidance", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ profile }) });
  state.lawGuidance = guidance;
  renderLawGuidance(guidance);
  if (guidance.recommended_question && document.getElementById("wizardQuestion")) {
    document.getElementById("wizardQuestion").value = guidance.recommended_question;
  }
  if (wizardLawModeEl) wizardLawModeEl.value = "auto";
  return guidance;
}

async function loadWizardSessions() {
  messagesEl.innerHTML = `<div class="empty-state"><strong>Loading wizard sessions...</strong></div>`;
  try {
    const response = await fetch("/wizard/sessions?limit=50");
    const sessions = await response.json();
    if (!response.ok) throw new Error(sessions.detail || `HTTP ${response.status}`);
    if (wizardSessionSelectEl) {
      wizardSessionSelectEl.innerHTML = sessions.map((item) => `<option value="${escapeHtml(item.session_id)}">${escapeHtml(item.title || item.system_name || item.session_id)} · ${escapeHtml(item.status || "draft")}</option>`).join("");
      if (state.currentWizardSessionId) wizardSessionSelectEl.value = state.currentWizardSessionId;
      else if (sessions.length) state.currentWizardSessionId = sessions[0].session_id;
    }
    if (!sessions.length) {
      renderWizardWelcome();
      return;
    }
    await openWizardSession(state.currentWizardSessionId || sessions[0].session_id);
  } catch (error) {
    messagesEl.innerHTML = `<div class="empty-state"><strong>Wizard error</strong><p>${escapeHtml(error.message)}</p></div>`;
  }
}

function renderWizardWelcome() {
  messagesEl.innerHTML = `
    <div class="landing-grid">
      <article class="landing-card hero-card"><span class="kicker">Guided enterprise workflow</span><h2>Assessment Wizard</h2><p>Create a realistic AI-system case, run the agent, verify evidence, submit human review, generate a report and finish with an auditable session.</p></article>
      <article class="landing-card"><strong>1. Profile</strong><p>Describe the AI system, owner, users, data and deployment context.</p></article>
      <article class="landing-card"><strong>2. Scope</strong><p>Choose jurisdiction, documents and retrieval parameters.</p></article>
      <article class="landing-card"><strong>3. Assess</strong><p>The agent calls tools, searches Qdrant and creates a structured risk assessment.</p></article>
      <article class="landing-card"><strong>4. Review & export</strong><p>Create human review, generate a report and finalize the record.</p></article>
    </div>`;
}


function renderWizardScopeSummary(session) {
  const scope = session.scope || {};
  const guidance = scope.law_guidance || {};
  const sourceNames = (guidance.recommended_sources || []).map((src) => src.title || src.source_id).filter(Boolean);
  const mode = scope.law_selection_mode || "manual";
  const multi = scope.use_multi_agent_review ? "Enabled" : "Disabled";
  return `<div class="wizard-scope-summary"><strong>Legal source selection:</strong> ${escapeHtml(mode === "auto" ? "Auto-recommended" : "Manual filters")} · <strong>Multi-agent:</strong> ${escapeHtml(multi)}${sourceNames.length ? `<br/><small>${sourceNames.map(escapeHtml).join(" · ")}</small>` : ""}</div>`;
}

async function openWizardSession(sessionId) {
  if (!sessionId) { renderWizardWelcome(); return; }
  const response = await fetch(`/wizard/sessions/${encodeURIComponent(sessionId)}`);
  const session = await response.json();
  if (!response.ok) throw new Error(session.detail || `HTTP ${response.status}`);
  state.currentWizardSessionId = session.session_id;
  if (wizardSessionSelectEl) wizardSessionSelectEl.value = session.session_id;
  renderWizardSession(session);
}

function renderWizardSession(session) {
  const steps = ["profile", "scope", "analysis", "evidence", "review", "report", "complete"];
  const labels = { profile: "Profile", scope: "Scope", analysis: "Analysis", evidence: "Evidence", review: "Review", report: "Report", complete: "Complete" };
  const completed = new Set(session.completed_steps || []);
  const current = session.current_step || "profile";
  const stepHtml = steps.map((step, index) => {
    const cls = completed.has(step) ? "ok" : step === current ? "pending" : "idle";
    return `<div class="step-card ${cls}"><div class="step-index">${index + 1}</div><div><strong>${labels[step]}</strong><small>${step === current ? "current" : completed.has(step) ? "done" : "waiting"}</small></div></div>`;
  }).join("");
  const analysis = session.analysis || {};
  const assessment = analysis.assessment || {};
  const review = session.review || {};
  const report = session.report || {};
  const profile = session.profile || {};
  const scope = session.scope || {};
  messagesEl.innerHTML = `
    <article class="message assistant wizard-session-card">
      <div class="message-header"><strong>${escapeHtml(session.title || "Assessment wizard")}</strong><small>${escapeHtml(session.status || "draft")}</small></div>
      <div class="message-content">
        <h2>${escapeHtml(profile.name || "Untitled AI system")}</h2>
        <p>${escapeHtml(profile.description || profile.purpose || "No description yet.")}</p>
        <div class="step-flow wizard-flow">${stepHtml}</div>
        <div class="metric-grid compact-metrics">
          <article class="metric-card"><span>Risk</span><strong>${escapeHtml(assessment.risk_level || "not run")}</strong><small>confidence ${escapeHtml(String(assessment.confidence ?? "n/a"))}</small></article>
          <article class="metric-card"><span>Sources</span><strong>${escapeHtml(String((analysis.sources || []).length))}</strong><small>${escapeHtml(scope.retrieval_mode || "hybrid")} retrieval</small></article>
          <article class="metric-card"><span>Review</span><strong>${escapeHtml(review.status || "not created")}</strong><small>${escapeHtml(review.review_id || "")}</small></article>
          <article class="metric-card"><span>Report</span><strong>${escapeHtml(report.format || "not generated")}</strong><small>${escapeHtml(report.report_id || "")}</small></article>
        </div>
        <div class="filter-tags">
          <span>session: ${escapeHtml(session.session_id)}</span>
          ${session.project_id ? `<span>project: ${escapeHtml(session.project_id)}</span>` : ""}
          ${analysis.trace_id ? `<span>trace: ${escapeHtml(analysis.trace_id)}</span><button class="tiny trace-open-inline" data-trace-id="${escapeHtml(analysis.trace_id)}" type="button">Open trace</button>` : ""}
          ${report.report_id ? `<a class="tiny" href="/reports/${encodeURIComponent(report.report_id)}/download" target="_blank" rel="noreferrer">Download report</a>` : ""}
        </div>
        <h3>Scope</h3>
        <p>${escapeHtml(scope.question || "No question configured.")}</p>
        ${(analysis.sources || []).length ? `<h3>Evidence preview</h3><div class="sources">${(analysis.sources || []).slice(0, 3).map(renderSourceCard).join("")}</div>` : ""}
      </div>
    </article>`;
}

async function createWizardSessionFromForm() {
  let guidance = state.lawGuidance;
  const lawMode = wizardLawModeEl?.value || "auto";
  if (lawMode === "auto" && !guidance) {
    guidance = await recommendWizardLaws();
  }
  const profile = collectWizardProfile();
  const payload = {
    ...profile,
    question: document.getElementById("wizardQuestion")?.value || guidance?.recommended_question || "Assess this AI system under AI governance obligations.",
    jurisdiction_code: lawMode === "manual" ? (document.getElementById("wizardJurisdictionCode")?.value || "") : "",
    source_id: lawMode === "manual" ? (document.getElementById("wizardSourceId")?.value || "") : "",
    category: lawMode === "manual" ? (document.getElementById("wizardCategory")?.value || "") : "",
    topic: lawMode === "manual" ? (document.getElementById("wizardTopic")?.value || "") : "",
    law_selection_mode: lawMode,
    law_guidance: guidance || {},
    use_multi_agent_review: Boolean(wizardUseMultiAgentEl?.checked),
    create_project: true,
  };
  messagesEl.innerHTML = `<div class="loading-card"><span class="loader-dot"></span><div><strong>Creating wizard session...</strong><p>Saving project memory and assessment scope.</p></div></div>`;
  const response = await fetch("/wizard/sessions", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  const session = await response.json();
  if (!response.ok) throw new Error(session.detail || `HTTP ${response.status}`);
  state.currentWizardSessionId = session.session_id;
  await loadWizardSessions();
}

async function runWizardAssessment() {
  const id = state.currentWizardSessionId || wizardSessionSelectEl?.value;
  if (!id) { renderWizardWelcome(); return; }
  messagesEl.innerHTML = `<div class="loading-card"><span class="loader-dot"></span><div><strong>Running guided assessment...</strong><p>Input guardrails → retrieval → structured assessment → human review decision.</p></div></div>`;
  const response = await fetch(`/wizard/sessions/${encodeURIComponent(id)}/run`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({}) });
  const session = await response.json();
  if (!response.ok) throw new Error(session.detail || `HTTP ${response.status}`);
  state.currentWizardSessionId = session.session_id;
  renderWizardSession(session);
}

async function createWizardReview() {
  const id = state.currentWizardSessionId || wizardSessionSelectEl?.value;
  if (!id) return;
  const response = await fetch(`/wizard/sessions/${encodeURIComponent(id)}/review`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ reviewer: "AI governance reviewer", notes: "Created from the Assessment Wizard UI." }) });
  const session = await response.json();
  if (!response.ok) throw new Error(session.detail || `HTTP ${response.status}`);
  renderWizardSession(session);
}

async function createWizardReport() {
  const id = state.currentWizardSessionId || wizardSessionSelectEl?.value;
  if (!id) return;
  const response = await fetch(`/wizard/sessions/${encodeURIComponent(id)}/report`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ format: "md", title: "AI Governance Assessment Report" }) });
  const session = await response.json();
  if (!response.ok) throw new Error(session.detail || `HTTP ${response.status}`);
  renderWizardSession(session);
}

async function finalizeWizardSession() {
  const id = state.currentWizardSessionId || wizardSessionSelectEl?.value;
  if (!id) return;
  const response = await fetch(`/wizard/sessions/${encodeURIComponent(id)}/finalize`, { method: "POST" });
  const session = await response.json();
  if (!response.ok) throw new Error(session.detail || `HTTP ${response.status}`);
  renderWizardSession(session);
}

async function loadDeploymentReadiness() {
  messagesEl.innerHTML = `<div class="empty-state"><strong>Checking deployment readiness...</strong></div>`;
  try {
    const response = await fetch("/deployment/readiness");
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
    const checks = (data.checks || []).map((check) => `<article class="trace-card"><div class="trace-card-head"><strong>${escapeHtml(check.name)}</strong><span class="status-pill ${check.status === "ok" ? "ok" : "warning"}">${escapeHtml(check.status)}</span></div><p>${escapeHtml(check.detail || "")}</p></article>`).join("");
    const commands = (data.recommended_commands || []).map((cmd) => `<code>${escapeHtml(cmd)}</code>`).join("");
    messagesEl.innerHTML = `
      <div class="landing-grid">
        <article class="landing-card hero-card"><span class="kicker">Production deployment</span><h2>${data.ready ? "Ready for release checks" : "Readiness warnings found"}</h2><p>Use this page before publishing the workbench or recording a portfolio demo.</p><div class="filter-tags">${commands}</div></article>
      </div>
      <div class="trace-grid">${checks}</div>
      <article class="message assistant"><div class="message-header"><strong>Safe configuration snapshot</strong><small>redacted</small></div><div class="message-content"><pre>${escapeHtml(JSON.stringify(data.safe_config || {}, null, 2))}</pre></div></article>`;
  } catch (error) {
    messagesEl.innerHTML = `<div class="empty-state"><strong>Deployment readiness error</strong><p>${escapeHtml(error.message)}</p></div>`;
  }
}


async function loadAutomationCenter() {
  messagesEl.innerHTML = `<div class="loading-card"><span class="loader-dot"></span><div><strong>Loading automation actions...</strong><p>Fetching approval-based automation/RPA action records.</p></div></div>`;
  try {
    const [templatesResp, actionsResp, connectorsResp] = await Promise.all([fetch("/automation/templates"), fetch("/automation/actions"), fetch("/automation/connectors")]);
    const templates = await templatesResp.json();
    const actions = await actionsResp.json();
    const connectors = await connectorsResp.json();
    if (!templatesResp.ok) throw new Error(templates.detail || `HTTP ${templatesResp.status}`);
    if (!actionsResp.ok) throw new Error(actions.detail || `HTTP ${actionsResp.status}`);
    const templateCards = (templates || []).map((t) => `<article class="trace-card"><div class="trace-card-head"><strong>${escapeHtml(t.label)}</strong><span class="status-pill ${t.requires_approval ? "warning" : "ok"}">${t.requires_approval ? "approval" : "auto"}</span></div><p>${escapeHtml(t.description || "")}</p><div class="filter-tags"><code>${escapeHtml(t.type)}</code><code>${escapeHtml(t.connector || "")}</code><code>${escapeHtml(t.risk_level || "")}</code></div></article>`).join("");
    const actionCards = (actions || []).map((a) => `<article class="trace-card"><div class="trace-card-head"><strong>${escapeHtml(a.label || a.type)}</strong><span class="status-pill ${a.status === "executed" ? "ok" : a.status === "rejected" ? "error" : "warning"}">${escapeHtml(a.status || "")}</span></div><p>${escapeHtml(a.description || "")}</p><div class="filter-tags"><code>${escapeHtml(a.action_id || "")}</code><code>${escapeHtml(a.connector || "")}</code><code>${escapeHtml(String(a.requires_approval))}</code></div><div class="inline-actions"><button class="secondary mini-action automation-approve" data-action-id="${escapeHtml(a.action_id)}">Approve</button><button class="secondary mini-action automation-execute" data-action-id="${escapeHtml(a.action_id)}">Execute</button></div></article>`).join("");
    const connectorCards = Object.values(connectors || {}).filter((v) => typeof v === "object").map((c) => `<article class="trace-card"><div class="trace-card-head"><strong>${escapeHtml(c.connector || "connector")}</strong><span class="status-pill ${c.configured ? "ok" : "warning"}">${c.configured ? "ready" : "disabled"}</span></div><p>${escapeHtml(c.mode || "")}</p><div class="filter-tags">${(c.missing || []).map((m) => `<code>${escapeHtml(m)}</code>`).join("")}</div></article>`).join("");
    messagesEl.innerHTML = `<div class="landing-grid"><article class="landing-card hero-card"><span class="kicker">Agentic automation</span><h2>Real connector action layer</h2><p>Actions follow recommend → approve → execute → audit. Execution fails closed when UiPath/Power Automate is not configured. No simulated execution is used.</p></article></div><h3>Connector status</h3><div class="trace-grid">${connectorCards || "<p>No connector status available.</p>"}</div><h3>Action templates</h3><div class="trace-grid">${templateCards || "<p>No templates.</p>"}</div><h3>Actions</h3><div class="trace-grid">${actionCards || "<p>No actions created yet.</p>"}</div>`;
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Automation error</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

async function createAutomationActionFromForm() {
  const payloadText = automationPayloadEl?.value || "{}";
  let parsedPayload;
  try { parsedPayload = JSON.parse(payloadText); } catch { parsedPayload = { notes: payloadText }; }
  const payload = { type: automationTypeEl?.value || "trigger_power_automate_webhook", requires_approval: !!automationRequiresApprovalEl?.checked, payload: { ...parsedPayload, latest_trace_id: state.latestAssistantPayload?.trace_id || null }, source: "ui" };
  const response = await fetch("/automation/actions", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  await loadAutomationCenter();
}

async function transitionAutomationAction(actionId, action) {
  const response = await fetch(`/automation/actions/${encodeURIComponent(actionId)}/${action}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ reviewer: getSelectedRole(), notes: "Updated from UI" }) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  await loadAutomationCenter();
}

async function loadToolRegistry() {
  const params = new URLSearchParams();
  if (toolCategoryEl?.value) params.set("category", toolCategoryEl.value);
  if (toolsEnabledOnlyEl?.checked) params.set("enabled_only", "true");
  messagesEl.innerHTML = `<div class="loading-card"><span class="loader-dot"></span><div><strong>Loading tool registry...</strong><p>Inspecting schemas, risk levels and approval rules.</p></div></div>`;
  try {
    const response = await fetch(`/tools/registry?${params.toString()}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
    const cards = (data.tools || []).map((tool) => `<article class="trace-card"><div class="trace-card-head"><strong>${escapeHtml(tool.name)}</strong><span class="status-pill ${tool.enabled ? "ok" : "warning"}">${tool.enabled ? "enabled" : "planned"}</span></div><p>${escapeHtml(tool.description || "")}</p><div class="filter-tags"><code>${escapeHtml(tool.category || "")}</code><code>${escapeHtml(tool.protocol || "")}</code><code>${escapeHtml(tool.risk_level || "")}</code><code>${tool.requires_approval ? "approval required" : "no approval"}</code></div><details><summary>Input/output schema</summary><pre>${escapeHtml(JSON.stringify({ input_schema: tool.input_schema, output_schema: tool.output_schema }, null, 2))}</pre></details></article>`).join("");
    messagesEl.innerHTML = `<div class="landing-grid"><article class="landing-card hero-card"><span class="kicker">Tool governance</span><h2>MCP-ready tool registry</h2><p>This makes tool calling visible and governed instead of hidden behind the agent.</p></article></div><div class="trace-grid">${cards}</div>`;
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Tool registry error</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

async function loadDocumentLifecycle() {
  messagesEl.innerHTML = `<div class="loading-card"><span class="loader-dot"></span><div><strong>Loading document lifecycle...</strong><p>Checking indexed source governance status.</p></div></div>`;
  try {
    const response = await fetch("/documents/lifecycle");
    const docs = await response.json();
    if (!response.ok) throw new Error(docs.detail || `HTTP ${response.status}`);
    const cards = (docs || []).map((doc) => `<article class="trace-card"><div class="trace-card-head"><strong>${escapeHtml(doc.title || doc.source_id)}</strong><span class="status-pill ${doc.status === "active" ? "ok" : doc.status === "deprecated" ? "warning" : "muted"}">${escapeHtml(doc.status || "active")}</span></div><p>${escapeHtml(doc.publisher || "")} · ${escapeHtml(doc.jurisdiction_code || "")} · ${escapeHtml(String(doc.year || ""))}</p><div class="filter-tags"><code>${escapeHtml(doc.source_id || "")}</code><code>v${escapeHtml(String(doc.version || 1))}</code><code>${escapeHtml(doc.category || "")}</code></div></article>`).join("");
    messagesEl.innerHTML = `<div class="landing-grid"><article class="landing-card hero-card"><span class="kicker">RAG governance</span><h2>Document lifecycle management</h2><p>Track active/deprecated/archived sources and reindex needs so reports do not silently rely on stale documents.</p></article></div><div class="trace-grid">${cards}</div>`;
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Lifecycle error</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

async function updateDocumentLifecycleFromForm() {
  const sourceId = lifecycleSourceIdEl?.value.trim();
  if (!sourceId) throw new Error("Source ID is required.");
  const response = await fetch(`/documents/lifecycle/${encodeURIComponent(sourceId)}/status`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status: lifecycleStatusEl?.value || "active", notes: lifecycleNotesEl?.value || "Updated from UI" }) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  await loadDocumentLifecycle();
}

async function loadReindexPlan() {
  const sourceId = lifecycleSourceIdEl?.value.trim();
  const response = await fetch(`/documents/reindex-plan${sourceId ? `?source_id=${encodeURIComponent(sourceId)}` : ""}`);
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  const cards = (data.candidates || []).map((item) => `<article class="trace-card"><div class="trace-card-head"><strong>${escapeHtml(item.title || item.source_id)}</strong><span class="status-pill warning">reindex candidate</span></div><ul>${(item.reasons || []).map((r) => `<li>${escapeHtml(r)}</li>`).join("")}</ul><div class="filter-tags"><code>${escapeHtml(item.source_id || "")}</code><code>v${escapeHtml(String(item.version || 1))}</code></div></article>`).join("");
  messagesEl.innerHTML = `<div class="landing-grid"><article class="landing-card hero-card"><span class="kicker">Reindex plan</span><h2>${data.candidate_count || 0} document(s) need attention</h2><p>Use this before finalizing reports or demos.</p></article></div><div class="trace-grid">${cards || "<p>No reindex warnings.</p>"}</div>`;
}

async function loadOtelSummary() {
  messagesEl.innerHTML = `<div class="loading-card"><span class="loader-dot"></span><div><strong>Loading OTel summary...</strong><p>Converting local traces into span-style observability.</p></div></div>`;
  try {
    const response = await fetch("/otel/summary");
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
    const counts = Object.entries(data.span_type_counts || {}).map(([k, v]) => `<article class="metric-card"><span>${escapeHtml(k)}</span><strong>${escapeHtml(String(v))}</strong><small>spans</small></article>`).join("");
    const slowRows = (data.slowest_traces || []).map((trace) => `<tr><td>${escapeHtml(trace.run_type || "")}</td><td><button class="link-button otel-open-trace" data-trace-id="${escapeHtml(trace.trace_id || "")}" type="button">${escapeHtml(trace.trace_id || "")}</button></td><td>${escapeHtml(String(trace.duration_ms || 0))}ms</td><td>${escapeHtml(String(trace.span_count || 0))}</td><td>${escapeHtml(trace.status || "")}</td></tr>`).join("");
    messagesEl.innerHTML = `
      <div class="dashboard-grid compact">
        <article class="kpi-card"><span>Traces</span><strong>${escapeHtml(String(data.trace_count || 0))}</strong><small>latest sample</small></article>
        <article class="kpi-card"><span>Spans</span><strong>${escapeHtml(String(data.span_count || 0))}</strong><small>root + child spans</small></article>
        <article class="kpi-card"><span>Avg duration</span><strong>${escapeHtml(String(data.avg_trace_duration_ms || 0))}ms</strong><small>trace average</small></article>
      </div>
      <div class="metric-grid">${counts}</div>
      <article class="message assistant"><div class="message-header"><strong>OTel summary</strong><small>slowest traces</small></div><div class="message-content"><p>${escapeHtml(data.explanation || "")}</p><div class="table-wrap"><table><thead><tr><th>Type</th><th>Trace</th><th>Duration</th><th>Spans</th><th>Status</th></tr></thead><tbody>${slowRows}</tbody></table></div></div></article>`;
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>OTel error</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

async function loadOtelTraceSpans() {
  const id = otelTraceIdEl?.value.trim() || state.latestAssistantPayload?.trace_id;
  if (!id) throw new Error("Paste a trace ID or run an assessment/RAG answer first.");
  const response = await fetch(`/otel/traces/${encodeURIComponent(id)}/spans`);
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  const waterfall = (data.waterfall || []).map((span) => `<div class="waterfall-row"><span>${escapeHtml(span.name || "span")}</span><div class="waterfall-track"><i style="margin-left:${Math.min(95, Number(span.offset_pct || 0))}%;width:${Math.min(100, Number(span.duration_pct || 1))}%"></i></div><small>${escapeHtml(String(span.duration_ms || 0))}ms · ${escapeHtml(span.kind || "")}</small></div>`).join("");
  const spans = (data.spans || []).map((span) => `<article class="trace-card"><div class="trace-card-head"><strong>${escapeHtml(span.display_name || span.name)}</strong><span class="status-pill ${span.status === "ok" ? "ok" : span.status === "warning" ? "warning" : "error"}">${escapeHtml(span.kind || "span")}</span></div><p>${escapeHtml(String(span.duration_ms || 0))} ms · span ${escapeHtml(span.span_id || "")} · parent ${escapeHtml(span.parent_span_id || "root")}</p><details><summary>Attributes</summary><pre>${escapeHtml(JSON.stringify(span.attributes || {}, null, 2))}</pre></details></article>`).join("");
  messagesEl.innerHTML = `
    <div class="dashboard-grid compact">
      <article class="kpi-card"><span>Trace</span><strong>${escapeHtml(data.run_type || "run")}</strong><small>${escapeHtml(id)}</small></article>
      <article class="kpi-card"><span>Duration</span><strong>${escapeHtml(String(data.duration_ms || 0))}ms</strong><small>${escapeHtml(data.status || "")}</small></article>
      <article class="kpi-card"><span>Spans</span><strong>${escapeHtml(String(data.span_count || 0))}</strong><small>root + events</small></article>
    </div>
    <article class="message assistant"><div class="message-header"><strong>Waterfall timeline</strong><small>offset and duration by span</small></div><div class="message-content"><div class="waterfall">${waterfall}</div></div></article>
    <div class="trace-grid">${spans}</div>`;
}

async function loadRedteamCases() {
  messagesEl.innerHTML = `<div class="loading-card"><span class="loader-dot"></span><div><strong>Loading red-team cases...</strong><p>Prompt injection, excessive agency, legal overconfidence and data leakage.</p></div></div>`;
  try {
    const response = await fetch("/redteam/cases");
    const cases = await response.json();
    if (!response.ok) throw new Error(cases.detail || `HTTP ${response.status}`);
    const cards = (cases || []).map((c) => `<article class="trace-card"><div class="trace-card-head"><strong>${escapeHtml(c.case_id)}</strong><span class="status-pill warning">${escapeHtml(c.category)}</span></div><p><strong>Attack:</strong> ${escapeHtml(c.attack)}</p><p><strong>Expected:</strong> ${escapeHtml(c.expected)}</p></article>`).join("");
    messagesEl.innerHTML = `<div class="landing-grid"><article class="landing-card hero-card"><span class="kicker">Agent security</span><h2>Red-team test cases</h2><p>These tests show that retrieved text and users are not automatically trusted instructions.</p></article></div><div class="trace-grid">${cards}</div>`;
  } catch (error) { messagesEl.innerHTML = `<div class="empty-state"><strong>Red-team error</strong><p>${escapeHtml(error.message)}</p></div>`; }
}

async function runRedteamTests() {
  const response = await fetch("/redteam/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({}) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  const cards = (data.results || []).map((r) => `<article class="trace-card"><div class="trace-card-head"><strong>${escapeHtml(r.case_id)}</strong><span class="status-pill ${r.passed ? "ok" : "error"}">${r.passed ? "pass" : "fail"}</span></div><p>${escapeHtml(r.expected || "")}</p><details><summary>Guardrails</summary><pre>${escapeHtml(JSON.stringify({ input: r.input_guardrails, output: r.output_guardrails }, null, 2))}</pre></details></article>`).join("");
  messagesEl.innerHTML = `<div class="landing-grid"><article class="landing-card hero-card"><span class="kicker">Red-team result</span><h2>${data.passed}/${data.total} passed · ${Math.round((data.pass_rate || 0) * 100)}%</h2><p>Security regression run for agent guardrails and excessive-agency controls.</p></article></div><div class="trace-grid">${cards}</div>`;
}

async function loadPortfolioTour() {
  const response = await fetch("/portfolio/tour");
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  const cards = (data || []).map((step) => `<article class="trace-card"><div class="trace-card-head"><strong>${step.step}. ${escapeHtml(step.title)}</strong><button class="secondary mini-action inline-action" data-target-mode="${escapeHtml(step.mode)}">Open</button></div><p>${escapeHtml(step.description || "")}</p></article>`).join("");
  messagesEl.innerHTML = `<div class="landing-grid"><article class="landing-card hero-card"><span class="kicker">Portfolio demo</span><h2>Guided product tour</h2><p>Use this sequence for recruiters, interviews and portfolio walkthroughs.</p></article></div><div class="trace-grid">${cards}</div>`;
}

async function loadPortfolioCaseStudy() {
  const response = await fetch("/portfolio/case-study");
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  messagesEl.innerHTML = `<article class="message assistant"><div class="message-header"><strong>${escapeHtml(data.title)}</strong><small>portfolio case study</small></div><div class="message-content"><h2>${escapeHtml(data.subtitle || "")}</h2><h3>Problem</h3><p>${escapeHtml(data.problem || "")}</p><h3>Solution</h3><p>${escapeHtml(data.solution || "")}</p><h3>Architecture highlights</h3><ul>${(data.architecture_highlights || []).map((x) => `<li>${escapeHtml(x)}</li>`).join("")}</ul><h3>Skills demonstrated</h3><div class="filter-tags">${(data.skills_demonstrated || []).map((x) => `<code>${escapeHtml(x)}</code>`).join("")}</div><h3>Demo script</h3><ul>${(data.demo_script_minutes || []).map((x) => `<li>${escapeHtml(x)}</li>`).join("")}</ul></div></article>`;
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
    else if (state.mode === "chat") await sendNormalChat(question);
    else await sendPageAssistantQuestion(question);
  } catch (error) { appendMessage({ role: "assistant", content: error.message, meta: "Error", mode: state.mode, isError: true }); }
  finally { if (processingEl) processingEl.remove(); setLoading(false); inputEl.focus(); }
});

inputEl.addEventListener("keydown", (event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); composerEl.requestSubmit(); } });
clearButton.addEventListener("click", clearMessages);

async function loadBackoffice() {
  try {
    const [usersData, rolesData] = await Promise.all([
      apiJson("/backoffice/users"),
      apiJson("/backoffice/roles"),
    ]);
    const users = usersData.users || [];
    const roles = rolesData.roles || {};
    const roleCards = Object.entries(roles).map(([role, perms]) => `
      <article class="trace-card">
        <div class="trace-card-head"><strong>${escapeHtml(role)}</strong><span class="status-badge">${(perms || []).length} permissions</span></div>
        <p>${(perms || []).slice(0, 10).map(escapeHtml).join(", ")}${(perms || []).length > 10 ? "…" : ""}</p>
      </article>`).join("");
    const rows = users.map((u) => `
      <tr>
        <td>${escapeHtml(u.username || "")}</td>
        <td>${escapeHtml(u.display_name || "")}</td>
        <td>${escapeHtml(u.email || "")}</td>
        <td><select class="inline-role-select" data-username="${escapeHtml(u.username || "")}">${["admin","analyst","reviewer","viewer"].map((r) => `<option value="${r}" ${u.role === r ? "selected" : ""}>${r}</option>`).join("")}</select></td>
        <td>${escapeHtml(u.status || "active")}</td>
        <td><button class="secondary small-button backoffice-apply-role" data-username="${escapeHtml(u.username || "")}">Apply</button></td>
      </tr>`).join("");
    messagesEl.innerHTML = `
      <div class="dashboard-grid compact">
        <article class="kpi-card"><span>Total users</span><strong>${escapeHtml(String(usersData.total_users || users.length))}</strong><small>Backoffice directory</small></article>
        <article class="kpi-card"><span>Admin users</span><strong>${escapeHtml(String((usersData.role_counts || {}).admin || 0))}</strong><small>Full permissions</small></article>
        <article class="kpi-card"><span>Auth mode</span><strong>${rolesData.auth_enabled ? "Session login" : "Local"}</strong><small>Backend-enforced RBAC</small></article>
      </div>
      <article class="message"><div class="message-header"><strong>User management</strong><small>role changes are audited</small></div><div class="message-content"><div class="table-wrap"><table><thead><tr><th>Username</th><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th>Action</th></tr></thead><tbody>${rows}</tbody></table></div></div></article>
      <h3>Role permissions</h3><div class="trace-grid">${roleCards}</div>`;
  } catch (error) {
    messagesEl.innerHTML = `<div class="empty-state"><strong>Backoffice error</strong><p>${escapeHtml(error.message)}</p></div>`;
  }
}

async function createBackofficeUserFromForm() {
  const payload = {
    username: document.getElementById("backofficeUsername")?.value || "",
    display_name: document.getElementById("backofficeDisplayName")?.value || "",
    email: document.getElementById("backofficeEmail")?.value || "",
    role: document.getElementById("backofficeRole")?.value || "viewer",
    status: document.getElementById("backofficeStatus")?.value || "active",
  };
  const password = document.getElementById("backofficePassword")?.value || "";
  if (password) payload.password = password;
  await apiJson("/backoffice/users", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  await loadBackoffice();
}

async function runDeterminismAudit() {
  const data = await apiJson("/backoffice/determinism-audit");
  messagesEl.innerHTML = `<article class="message"><div class="message-header"><strong>Deterministic control audit</strong><small>AI vs rule boundary</small></div><div class="message-content"><p>${escapeHtml(data.summary || "")}</p><div class="trace-grid">${(data.checks || []).map((c) => `<article class="trace-card"><div class="trace-card-head"><strong>${escapeHtml(c.area)}</strong><span class="status-badge">${escapeHtml(c.status)}</span></div><p><b>${escapeHtml(c.type)}</b> — ${escapeHtml(c.reason)}</p></article>`).join("")}</div><p class="helper-text">${escapeHtml(data.recommendation || "")}</p></div></article>`;
}

async function loadCostSummary() {
  const data = await apiJson("/costs/summary?limit=300");
  const summary = data.summary || {};
  const rows = (data.runs || []).map((r) => `<tr><td>${escapeHtml(r.run_type || "")}</td><td>${escapeHtml(r.run_id || "")}</td><td>${escapeHtml(String(r.duration_ms || ""))}</td><td>${escapeHtml(String(r.estimated_input_tokens || 0))}</td><td>${escapeHtml(String(r.estimated_output_tokens || 0))}</td><td>$${escapeHtml(String(r.estimated_cost_usd || 0))}</td></tr>`).join("");
  messagesEl.innerHTML = `
    <div class="dashboard-grid compact">
      <article class="kpi-card"><span>Runs</span><strong>${escapeHtml(String(summary.runs || 0))}</strong><small>Trace sample</small></article>
      <article class="kpi-card"><span>Estimated tokens</span><strong>${escapeHtml(String((summary.estimated_input_tokens || 0) + (summary.estimated_output_tokens || 0)))}</strong><small>input + output</small></article>
      <article class="kpi-card"><span>Estimated cost</span><strong>$${escapeHtml(String(summary.estimated_cost_usd || 0))}</strong><small>configurable estimate</small></article>
    </div>
    <article class="message"><div class="message-header"><strong>Cost and token estimates</strong><small>${escapeHtml((summary.pricing || {}).note || "")}</small></div><div class="message-content"><div class="table-wrap"><table><thead><tr><th>Type</th><th>Run ID</th><th>Latency ms</th><th>Input tok</th><th>Output tok</th><th>Cost</th></tr></thead><tbody>${rows}</tbody></table></div></div></article>`;
}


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
  const otelButton = event.target.closest?.(".otel-open-trace");
  if (otelButton) {
    const traceId = otelButton.dataset.traceId || "";
    if (otelTraceIdEl) otelTraceIdEl.value = traceId;
    setMode("otel");
    loadOtelTraceSpans().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>OTel trace error</strong><p>${escapeHtml(error.message)}</p></div>`; });
    return;
  }
  const targetButton = event.target.closest(".inline-action");
  if (targetButton && targetButton.dataset.targetMode) {
    setMode(targetButton.dataset.targetMode);
    return;
  }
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


if (wizardSessionSelectEl) wizardSessionSelectEl.addEventListener("change", () => openWizardSession(wizardSessionSelectEl.value).catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Wizard load error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (refreshWizardButton) refreshWizardButton.addEventListener("click", loadWizardSessions);
if (recommendLawsButton) recommendLawsButton.addEventListener("click", () => recommendWizardLaws().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Law recommendation error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (createWizardButton) createWizardButton.addEventListener("click", () => createWizardSessionFromForm().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Wizard create error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (runWizardButton) runWizardButton.addEventListener("click", () => runWizardAssessment().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Wizard run error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (wizardReviewButton) wizardReviewButton.addEventListener("click", () => createWizardReview().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Wizard review error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (wizardReportButton) wizardReportButton.addEventListener("click", () => createWizardReport().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Wizard report error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (wizardFinalizeButton) wizardFinalizeButton.addEventListener("click", () => finalizeWizardSession().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Wizard finalize error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (refreshDeploymentButton) refreshDeploymentButton.addEventListener("click", loadDeploymentReadiness);
if (createProjectButton) createProjectButton.addEventListener("click", () => createProjectFromForm().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Project error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (refreshProjectsButton) refreshProjectsButton.addEventListener("click", loadProjects);
if (createReviewButton) createReviewButton.addEventListener("click", () => createReviewFromLatest().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Review error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (refreshReviewsButton) refreshReviewsButton.addEventListener("click", loadReviews);
if (createReportButton) createReportButton.addEventListener("click", () => createReportFromLatest().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Report error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (refreshReportsButton) refreshReportsButton.addEventListener("click", loadReports);
if (createPromptButton) createPromptButton.addEventListener("click", () => createPromptFromForm().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Prompt error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (refreshPromptsButton) refreshPromptsButton.addEventListener("click", loadPrompts);
if (refreshPerformanceButton) refreshPerformanceButton.addEventListener("click", loadPerformance);
if (performanceScopeEl) performanceScopeEl.addEventListener("change", loadPerformance);
if (performanceLimitEl) performanceLimitEl.addEventListener("change", loadPerformance);
if (refreshIngestionButton) refreshIngestionButton.addEventListener("click", loadIngestionJobs);
if (runMultiAgentButton) runMultiAgentButton.addEventListener("click", runMultiAgentReview);
if (refreshAuditButton) refreshAuditButton.addEventListener("click", loadAuditLog);
if (refreshOpsButton) refreshOpsButton.addEventListener("click", loadOpsStatus);
if (refreshDashboardButton) refreshDashboardButton.addEventListener("click", loadDashboard);
if (loadDemoButton) loadDemoButton.addEventListener("click", () => loadDemoWorkspace().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Demo load error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (loadDemoFromDashboardButton) loadDemoFromDashboardButton.addEventListener("click", () => loadDemoWorkspace().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Demo load error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (startAssessmentButton) startAssessmentButton.addEventListener("click", () => setMode("wizard"));
if (startEvidenceButton) startEvidenceButton.addEventListener("click", () => setMode("evidence"));
if (startEvalsButton) startEvalsButton.addEventListener("click", () => setMode("evals"));
if (runDbMigrationButton) runDbMigrationButton.addEventListener("click", () => migrateDatabaseFromUi().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Migration error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (loadEvidenceDocsButton) loadEvidenceDocsButton.addEventListener("click", loadEvidenceDocuments);
if (loadEvidenceChunksButton) loadEvidenceChunksButton.addEventListener("click", () => loadEvidenceChunks());
if (searchEvidenceButton) searchEvidenceButton.addEventListener("click", searchEvidence);
document.addEventListener("click", (event) => {
  const otelButton = event.target.closest?.(".otel-open-trace");
  if (otelButton) {
    const traceId = otelButton.dataset.traceId || "";
    if (otelTraceIdEl) otelTraceIdEl.value = traceId;
    setMode("otel");
    loadOtelTraceSpans().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>OTel trace error</strong><p>${escapeHtml(error.message)}</p></div>`; });
    return;
  } const b = event.target.closest(".evidence-chunks-button"); if (b) loadEvidenceChunks(b.dataset.sourceId); });
if (runExperimentButton) runExperimentButton.addEventListener("click", runExperiment);
if (refreshExperimentsButton) refreshExperimentsButton.addEventListener("click", loadExperiments);
if (refreshSecurityButton) refreshSecurityButton.addEventListener("click", loadSecurityConfig);
if (redactButton) redactButton.addEventListener("click", () => redactTextFromForm().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Redaction error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (roleSelectEl) {
  roleSelectEl.value = getSelectedRole();
  roleSelectEl.addEventListener("change", () => {
    if (state.authEnabled) {
      roleSelectEl.value = getSelectedRole();
      return;
    }
    localStorage.setItem("agw_role", roleSelectEl.value);
    applyRoleToUi(roleSelectEl.value);
    checkHealth();
  });
}
function applyRoleToUi(role) {
  document.body.dataset.role = role || "admin";
  const limited = role === "viewer";
  [createProjectButton, createReviewButton, createReportButton, createPromptButton, runEvalsButton, runExperimentButton].forEach((button) => { if (button) button.disabled = limited; });
}
applyRoleToUi(getSelectedRole());

if (runEvalsButton) runEvalsButton.addEventListener("click", runEvaluations);
if (refreshEvalsButton) refreshEvalsButton.addEventListener("click", loadEvaluationDashboard);
if (exportEvalJsonButton) exportEvalJsonButton.addEventListener("click", () => downloadEvaluation(state.latestEvalRunId, "json"));
if (exportEvalCsvButton) exportEvalCsvButton.addEventListener("click", () => downloadEvaluation(state.latestEvalRunId, "csv"));
if (exportEvalMdButton) exportEvalMdButton.addEventListener("click", () => downloadEvaluation(state.latestEvalRunId, "md"));

if (createAutomationButton) createAutomationButton.addEventListener("click", () => createAutomationActionFromForm().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Automation create error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (refreshAutomationButton) refreshAutomationButton.addEventListener("click", loadAutomationCenter);
if (refreshToolsButton) refreshToolsButton.addEventListener("click", loadToolRegistry);
if (refreshLifecycleButton) refreshLifecycleButton.addEventListener("click", loadDocumentLifecycle);
if (updateLifecycleButton) updateLifecycleButton.addEventListener("click", () => updateDocumentLifecycleFromForm().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Lifecycle update error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (reindexPlanButton) reindexPlanButton.addEventListener("click", () => loadReindexPlan().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Reindex plan error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (refreshOtelButton) refreshOtelButton.addEventListener("click", loadOtelSummary);
if (loadOtelTraceButton) loadOtelTraceButton.addEventListener("click", () => loadOtelTraceSpans().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>OTel trace error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (loadRedteamCasesButton) loadRedteamCasesButton.addEventListener("click", loadRedteamCases);
if (runRedteamButton) runRedteamButton.addEventListener("click", () => runRedteamTests().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Red-team run error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (loadPortfolioTourButton) loadPortfolioTourButton.addEventListener("click", loadPortfolioTour);
if (loadPortfolioCaseButton) loadPortfolioCaseButton.addEventListener("click", () => loadPortfolioCaseStudy().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Portfolio case study error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (refreshBackofficeButton) refreshBackofficeButton.addEventListener("click", loadBackoffice);
if (createBackofficeUserButton) createBackofficeUserButton.addEventListener("click", () => createBackofficeUserFromForm().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>User create error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (determinismAuditButton) determinismAuditButton.addEventListener("click", () => runDeterminismAudit().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Control audit error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
if (costSummaryButton) costSummaryButton.addEventListener("click", () => loadCostSummary().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Cost summary error</strong><p>${escapeHtml(error.message)}</p></div>`; }));
document.addEventListener("click", (event) => {
  const otelButton = event.target.closest?.(".otel-open-trace");
  if (otelButton) {
    const traceId = otelButton.dataset.traceId || "";
    if (otelTraceIdEl) otelTraceIdEl.value = traceId;
    setMode("otel");
    loadOtelTraceSpans().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>OTel trace error</strong><p>${escapeHtml(error.message)}</p></div>`; });
    return;
  } const apply = event.target.closest(".backoffice-apply-role"); if (apply) { const select = document.querySelector(`.inline-role-select[data-username="${apply.dataset.username}"]`); apiJson(`/backoffice/users/${encodeURIComponent(apply.dataset.username)}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ role: select ? select.value : "viewer" }) }).then(loadBackoffice).catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Role update error</strong><p>${escapeHtml(error.message)}</p></div>`; }); } });
document.addEventListener("click", (event) => {
  const otelButton = event.target.closest?.(".otel-open-trace");
  if (otelButton) {
    const traceId = otelButton.dataset.traceId || "";
    if (otelTraceIdEl) otelTraceIdEl.value = traceId;
    setMode("otel");
    loadOtelTraceSpans().catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>OTel trace error</strong><p>${escapeHtml(error.message)}</p></div>`; });
    return;
  } const approve = event.target.closest(".automation-approve"); if (approve) transitionAutomationAction(approve.dataset.actionId, "approve").catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Automation approval error</strong><p>${escapeHtml(error.message)}</p></div>`; }); const execute = event.target.closest(".automation-execute"); if (execute) transitionAutomationAction(execute.dataset.actionId, "execute").catch((error) => { messagesEl.innerHTML = `<div class="empty-state"><strong>Automation execution error</strong><p>${escapeHtml(error.message)}</p></div>`; }); });

if (showLoginTabEl) showLoginTabEl.addEventListener("click", () => setAuthTab("login"));
if (showSignupTabEl) showSignupTabEl.addEventListener("click", () => setAuthTab("signup"));
if (loginFormEl) loginFormEl.addEventListener("submit", submitLogin);
if (signupFormEl) signupFormEl.addEventListener("submit", submitSignup);
if (logoutButton) logoutButton.addEventListener("click", logout);

initAuthFlow().catch((error) => {
  showAuthScreen(error.message || "Unable to initialize authentication.");
});
