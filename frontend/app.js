const TOKEN_KEY = "kb_access_token";
const API = "/api/v1";

const state = {
  token: localStorage.getItem(TOKEN_KEY) || "",
  email: "",
  kbId: "",
  kbName: "",
  pollTimer: null,
};

const $ = (id) => document.getElementById(id);

function showToast(message) {
  const toast = $("toast");
  toast.textContent = message;
  toast.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => toast.classList.add("hidden"), 2200);
}

function showView(name) {
  $("view-auth").classList.toggle("hidden", name !== "auth");
  $("view-home").classList.toggle("hidden", name !== "home");
  $("view-kb").classList.toggle("hidden", name !== "kb");
}

function setAuthUi(loggedIn) {
  $("user-bar").classList.toggle("hidden", !loggedIn);
  if (!loggedIn) {
    $("user-email").textContent = "";
  }
}

function errorMessage(data, fallback) {
  if (!data) return fallback;
  if (typeof data.detail === "string") return data.detail;
  if (Array.isArray(data.detail)) {
    return data.detail.map((item) => item.msg || JSON.stringify(item)).join("; ");
  }
  if (data.error?.message) return data.error.message;
  return fallback;
}

async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (state.token) headers.set("Authorization", `Bearer ${state.token}`);
  if (options.json !== undefined) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API}${path}`, {
    ...options,
    headers,
    body: options.json !== undefined ? JSON.stringify(options.json) : options.body,
  });

  if (response.status === 204) return null;

  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }

  if (!response.ok) {
    if (response.status === 401) {
      logout(false);
      throw new Error("登录已失效，请重新登录");
    }
    throw new Error(errorMessage(data, `请求失败 (${response.status})`));
  }
  return data;
}

async function login(email, password) {
  const body = new URLSearchParams();
  body.set("username", email);
  body.set("password", password);

  const data = await api("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body,
  });

  state.token = data.access_token;
  localStorage.setItem(TOKEN_KEY, state.token);
  await bootstrap();
}

async function register(email, password) {
  await api("/auth/register", {
    method: "POST",
    json: { email, password },
  });
  await login(email, password);
}

function logout(showMessage = true) {
  state.token = "";
  state.email = "";
  state.kbId = "";
  localStorage.removeItem(TOKEN_KEY);
  stopPolling();
  setAuthUi(false);
  showView("auth");
  if (showMessage) showToast("已退出登录");
}

async function bootstrap() {
  if (!state.token) {
    showView("auth");
    setAuthUi(false);
    return;
  }

  try {
    const me = await api("/auth/me");
    state.email = me.email;
    $("user-email").textContent = me.email;
    setAuthUi(true);
    showView("home");
    await loadKnowledgeBases();
  } catch (error) {
    logout(false);
    $("auth-error").textContent = error.message;
  }
}

async function loadKnowledgeBases() {
  const list = $("kb-list");
  list.innerHTML = "<li class='meta'>加载中…</li>";
  const items = await api("/knowledge-bases");
  if (!items.length) {
    list.innerHTML = "<li class='meta'>还没有知识库，先创建一个。</li>";
    return;
  }

  list.innerHTML = "";
  for (const kb of items) {
    const li = document.createElement("li");
    const left = document.createElement("div");
    const button = document.createElement("button");
    button.type = "button";
    button.className = "linkish";
    button.textContent = kb.name;
    button.addEventListener("click", () => openKnowledgeBase(kb));
    const desc = document.createElement("div");
    desc.className = "meta";
    desc.textContent = kb.description || "无描述";
    left.append(button, desc);

    const right = document.createElement("div");
    right.className = "meta";
    right.textContent = new Date(kb.created_at).toLocaleString();
    li.append(left, right);
    list.appendChild(li);
  }
}

async function openKnowledgeBase(kb) {
  state.kbId = kb.id;
  state.kbName = kb.name;
  $("kb-title").textContent = kb.name;
  $("kb-subtitle").textContent = kb.description || "上传文档后即可提问";
  $("answer-box").classList.add("hidden");
  $("question-input").value = "";
  $("ask-status").textContent = "";
  $("upload-status").textContent = "";
  showView("kb");
  await loadDocuments();
  startPolling();
}

function statusClass(status) {
  if (status === "ready") return "ready";
  if (status === "failed") return "failed";
  return "processing";
}

function updateAskAvailability(docs) {
  const readyCount = docs.filter((doc) => doc.status === "ready").length;
  const failedCount = docs.filter((doc) => doc.status === "failed").length;
  const hint = $("ask-ready-hint");
  const askBtn = $("ask-btn");

  if (!docs.length) {
    hint.textContent = "还没有文档。请先上传 samples/fastapi_notes.txt（或任意 .txt/.md/.pdf）。";
    askBtn.disabled = true;
    return;
  }
  if (readyCount === 0) {
    hint.textContent =
      failedCount > 0
        ? "文档处理失败，请检查 API Key 后重新上传或调用 retry。"
        : "文档处理中，状态变为 ready 后再提问。";
    askBtn.disabled = true;
    return;
  }
  hint.textContent = `已有 ${readyCount} 份 ready 文档，可以提问。试试：依赖注入怎么用？ / 明天北京天气怎么样？`;
  askBtn.disabled = false;
}

async function loadDocuments() {
  const list = $("doc-list");
  list.innerHTML = "<li class='meta'>加载中…</li>";
  const docs = await api(`/knowledge-bases/${state.kbId}/documents`);
  $("doc-empty-hint").classList.toggle("hidden", docs.length > 0);
  updateAskAvailability(docs);

  if (!docs.length) {
    list.innerHTML = "<li class='meta'>还没有文档。上传后这里会显示处理状态。</li>";
    return;
  }

  list.innerHTML = "";
  for (const doc of docs) {
    const li = document.createElement("li");
    if (doc.status === "failed") li.classList.add("failed-doc");
    const left = document.createElement("div");
    left.innerHTML = `<div><strong>${escapeHtml(doc.filename)}</strong>
      <span class="status-pill ${statusClass(doc.status)}">${escapeHtml(doc.status)}</span></div>
      <div class="meta">chunks：${doc.chunk_count}</div>`;
    if (doc.error_message) {
      left.innerHTML += `<div class="meta error">${escapeHtml(doc.error_message)}</div>`;
    }

    const del = document.createElement("button");
    del.type = "button";
    del.className = "btn ghost";
    del.textContent = "删除";
    del.addEventListener("click", async () => {
      if (!confirm(`删除 ${doc.filename}？`)) return;
      await api(`/documents/${doc.id}`, { method: "DELETE" });
      showToast("已删除");
      await loadDocuments();
    });

    li.append(left, del);
    list.appendChild(li);
  }
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function startPolling() {
  stopPolling();
  state.pollTimer = setInterval(async () => {
    if (!state.kbId || $("view-kb").classList.contains("hidden")) return;
    try {
      await loadDocuments();
    } catch {
      /* 轮询失败时忽略，避免打断操作 */
    }
  }, 4000);
}

function stopPolling() {
  if (state.pollTimer) {
    clearInterval(state.pollTimer);
    state.pollTimer = null;
  }
}

function wireEvents() {
  $("auth-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    $("auth-error").textContent = "";
    const email = $("auth-email").value.trim();
    const password = $("auth-password").value;
    try {
      await login(email, password);
      showToast("登录成功");
    } catch (error) {
      $("auth-error").textContent = error.message;
    }
  });

  $("register-btn").addEventListener("click", async () => {
    $("auth-error").textContent = "";
    const email = $("auth-email").value.trim();
    const password = $("auth-password").value;
    try {
      await register(email, password);
      showToast("注册并登录成功");
    } catch (error) {
      $("auth-error").textContent = error.message;
    }
  });

  $("logout-btn").addEventListener("click", () => logout(true));
  $("refresh-kb-btn").addEventListener("click", () =>
    loadKnowledgeBases().catch((error) => showToast(error.message)),
  );
  $("back-home-btn").addEventListener("click", async () => {
    stopPolling();
    showView("home");
    await loadKnowledgeBases();
  });

  $("create-kb-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await api("/knowledge-bases", {
        method: "POST",
        json: {
          name: $("kb-name").value.trim(),
          description: $("kb-desc").value.trim() || null,
        },
      });
      $("kb-name").value = "";
      $("kb-desc").value = "";
      showToast("知识库已创建");
      await loadKnowledgeBases();
    } catch (error) {
      showToast(error.message);
    }
  });

  $("upload-btn").addEventListener("click", async () => {
    const file = $("file-input").files?.[0];
    if (!file) {
      showToast("先选择一个文件");
      return;
    }
    const form = new FormData();
    form.append("file", file);
    $("upload-btn").disabled = true;
    $("upload-status").textContent = "上传中…";
    try {
      const doc = await api(`/knowledge-bases/${state.kbId}/documents`, {
        method: "POST",
        body: form,
      });
      $("file-input").value = "";
      $("upload-status").textContent = `已提交处理：${doc.filename}（${doc.status}）`;
      showToast("上传成功，后台处理中");
      await loadDocuments();
    } catch (error) {
      $("upload-status").textContent = error.message;
      showToast(error.message);
    } finally {
      $("upload-btn").disabled = false;
    }
  });

  $("ask-btn").addEventListener("click", async () => {
    const question = $("question-input").value.trim();
    if (!question) {
      showToast("先输入问题");
      return;
    }
    $("ask-btn").disabled = true;
    $("ask-status").textContent = "检索并生成中…";
    $("answer-box").classList.add("hidden");
    try {
      const data = await api(`/knowledge-bases/${state.kbId}/ask`, {
        method: "POST",
        json: { question, top_k: 5 },
      });
      $("answer-text").textContent = data.answer;
      const list = $("citation-list");
      list.innerHTML = "";
      if (!data.citations.length) {
        list.innerHTML = "<li class='meta'>没有引用片段</li>";
      } else {
        for (const [index, hit] of data.citations.entries()) {
          const li = document.createElement("li");
          li.innerHTML = `<div><strong>[${index + 1}] ${escapeHtml(hit.filename)}</strong>
            <span class="meta">score=${hit.score.toFixed(3)}</span></div>
            <div class="meta">${escapeHtml(hit.content)}</div>`;
          list.appendChild(li);
        }
      }
      $("answer-box").classList.remove("hidden");
      $("ask-status").textContent = "完成";
    } catch (error) {
      $("ask-status").textContent = error.message;
      showToast(error.message);
    } finally {
      $("ask-btn").disabled = false;
    }
  });
}

wireEvents();
bootstrap();
