const DEFAULTS = {
  gemini: { baseUrl: "https://generativelanguage.googleapis.com/v1beta/openai", model: "gemini-3.5-flash-lite",
    hint: "aistudio.google.com 에서 결제 없이 키를 받습니다. 하루 호출 수에 한도가 있어요. 무료 티어 입력은 Google이 학습에 쓸 수 있습니다 (공개 기사 제목만 보냅니다)." },
  ollama: { baseUrl: "http://localhost:11434/v1", model: "qwen2.5:7b",
    hint: "Ollama 설치 후 모델을 받아 두세요 (예: ollama pull qwen2.5:7b). 확장에서 부르려면 환경 변수 OLLAMA_ORIGINS=chrome-extension://* 를 설정하고 Ollama를 다시 켜야 합니다." },
  custom: { baseUrl: "", model: "", hint: "OpenAI 호환 /chat/completions 를 지원하는 주소 (예: OpenRouter, Groq). 새 주소는 manifest의 host_permissions에도 추가해야 합니다." },
};

const $ = (id) => document.getElementById(id);
const status = (msg, cls = "") => { $("status").textContent = msg; $("status").className = cls; };

function current() {
  const provider = $("provider").value;
  const d = DEFAULTS[provider];
  return {
    provider,
    apiKey: $("apiKey").value.trim(),
    baseUrl: $("baseUrl").value.trim(),
    model: $("model").value.trim(),
    effBase: ($("baseUrl").value.trim() || d.baseUrl).replace(/\/+$/, ""),
    effModel: $("model").value.trim() || d.model,
  };
}

function refreshHints() {
  const d = DEFAULTS[$("provider").value];
  $("providerHint").textContent = d.hint;
  $("baseUrl").placeholder = d.baseUrl ? `비우면 ${d.baseUrl}` : "https://.../v1";
  $("model").placeholder = d.model ? `비우면 ${d.model}` : "모델 이름";
}

async function load() {
  const { settings } = await chrome.storage.local.get("settings");
  const s = settings || { provider: "gemini" };
  $("provider").value = s.provider || "gemini";
  $("apiKey").value = s.apiKey || "";
  $("baseUrl").value = s.baseUrl || "";
  $("model").value = s.model || "";
  refreshHints();
  showCacheInfo();
}

async function save() {
  const { provider, apiKey, baseUrl, model } = current();
  await chrome.storage.local.set({ settings: { provider, apiKey, baseUrl, model } });
  status("저장했습니다.", "ok");
}

function authHeaders(c) {
  return c.apiKey ? { Authorization: `Bearer ${c.apiKey}` } : {};
}

async function listModels() {
  const c = current();
  status("모델 목록을 불러오는 중…");
  try {
    const res = await fetch(`${c.effBase}/models`, { headers: authHeaders(c) });
    if (!res.ok) throw new Error(`${res.status} ${(await res.text()).slice(0, 200)}`);
    const data = await res.json();
    const names = (data.data || []).map((m) => String(m.id).replace(/^models\//, "")).sort();
    $("models").replaceChildren(...names.map((n) => Object.assign(document.createElement("option"), { value: n })));
    status(`${names.length}개 모델. 모델 칸을 누르면 고를 수 있어요.\n${names.slice(0, 15).join(", ")}${names.length > 15 ? " …" : ""}`, "ok");
  } catch (e) {
    status(`불러오기 실패: ${e.message}`, "err");
  }
}

async function test() {
  const c = current();
  const LIMIT = 30;
  const started = Date.now();
  const ctrl = new AbortController();
  const tick = setInterval(() => {
    const sec = Math.round((Date.now() - started) / 1000);
    status(`${c.effModel} 에 테스트 요청 중… ${sec}초`);
  }, 1000);
  const timer = setTimeout(() => ctrl.abort(), LIMIT * 1000);
  status(`${c.effModel} 에 테스트 요청 중… 0초`);
  try {
    const res = await fetch(`${c.effBase}/chat/completions`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders(c) },
      body: JSON.stringify({ model: c.effModel, messages: [{ role: "user", content: "'확인'이라고만 답해." }], temperature: 0 }),
      signal: ctrl.signal,
    });
    if (!res.ok) throw new Error(`${res.status} ${(await res.text()).slice(0, 300)}`);
    const data = await res.json();
    const sec = ((Date.now() - started) / 1000).toFixed(1);
    status(`연결됨 (${sec}초): ${data.choices[0].message.content.trim().slice(0, 50)}`, "ok");
  } catch (e) {
    const msg = e.name === "AbortError"
      ? `${LIMIT}초 동안 응답이 없어 멈췄습니다. "모델 목록 불러오기"로 키가 맞는지 먼저 확인하고, 목록에 있는 다른 flash 모델로 바꿔 보세요.`
      : e.message;
    status(`실패: ${msg}`, "err");
  } finally {
    clearInterval(tick);
    clearTimeout(timer);
  }
}

async function showCacheInfo() {
  const all = await chrome.storage.local.get(null);
  const n = Object.keys(all).filter((k) => (k.startsWith("c_") || k.startsWith("s_"))).length;
  $("cacheInfo").textContent = `저장된 사건 ${n}개`;
}

async function clearCache() {
  const all = await chrome.storage.local.get(null);
  await chrome.storage.local.remove(Object.keys(all).filter((k) => (k.startsWith("c_") || k.startsWith("s_"))));
  showCacheInfo();
  status("캐시를 지웠습니다.", "ok");
}

$("provider").addEventListener("change", refreshHints);
$("save").addEventListener("click", save);
$("listModels").addEventListener("click", listModels);
$("test").addEventListener("click", test);
$("clearCache").addEventListener("click", clearCache);
load();
