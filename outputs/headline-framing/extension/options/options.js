const DEFAULTS = {
  gemini: { baseUrl: "https://generativelanguage.googleapis.com/v1beta/openai", model: "gemini-3.5-flash-lite", compareModel: "gemini-3.5-flash",
    hint: "aistudio.google.com 에서 결제 없이 키를 받습니다. 하루 호출 수에 한도가 있어요. 무료 티어 입력은 Google이 학습에 쓸 수 있습니다 (공개 기사 제목만 보냅니다)." },
  ollama: { baseUrl: "http://localhost:11434/v1", model: "qwen2.5:7b", compareModel: "",
    hint: "Ollama 설치 후 모델을 받아 두세요 (예: ollama pull qwen2.5:7b). 확장에서 부르려면 환경 변수 OLLAMA_ORIGINS=chrome-extension://* 를 설정하고 Ollama를 다시 켜야 합니다." },
  custom: { baseUrl: "", model: "", compareModel: "", hint: "OpenAI 호환 /chat/completions 를 지원하는 주소 (예: OpenRouter, Groq). 새 주소는 manifest의 host_permissions에도 추가해야 합니다." },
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
    compareModel: $("compareModel").value.trim(),
    effBase: ($("baseUrl").value.trim() || d.baseUrl).replace(/\/+$/, ""),
    effModel: $("model").value.trim() || d.model,
    effCompare: $("compareModel").value.trim() || d.compareModel || $("model").value.trim() || d.model,
  };
}

function refreshHints() {
  const d = DEFAULTS[$("provider").value];
  $("providerHint").textContent = d.hint;
  $("baseUrl").placeholder = d.baseUrl ? `비우면 ${d.baseUrl}` : "https://.../v1";
  $("model").placeholder = d.model ? `비우면 ${d.model}` : "모델 이름";
  $("compareModel").placeholder = d.compareModel ? `비우면 ${d.compareModel}` : "비우면 위 모델과 같음";
}

async function load() {
  const { settings } = await chrome.storage.local.get("settings");
  const s = settings || { provider: "gemini" };
  $("provider").value = s.provider || "gemini";
  $("apiKey").value = s.apiKey || "";
  $("baseUrl").value = s.baseUrl || "";
  $("model").value = s.model || "";
  $("compareModel").value = s.compareModel || "";
  refreshHints();
  showCacheInfo();
}

async function save() {
  const { provider, apiKey, baseUrl, model, compareModel } = current();
  await chrome.storage.local.set({ settings: { provider, apiKey, baseUrl, model, compareModel } });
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

// 모델 하나에 짧은 요청을 보내 본다. 성공하면 걸린 초, 실패하면 Error
async function testOne(c, model, label, done) {
  const LIMIT = 30;
  const started = Date.now();
  const ctrl = new AbortController();
  const show = () => status(`${done}${label} ${model} 에 테스트 요청 중… ${Math.round((Date.now() - started) / 1000)}초`);
  const tick = setInterval(show, 1000);
  const timer = setTimeout(() => ctrl.abort(), LIMIT * 1000);
  show();
  try {
    const res = await fetch(`${c.effBase}/chat/completions`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders(c) },
      body: JSON.stringify({ model, messages: [{ role: "user", content: "'확인'이라고만 답해." }], temperature: 0 }),
      signal: ctrl.signal,
    });
    if (!res.ok) throw new Error(`${res.status} ${(await res.text()).slice(0, 300)}`);
    await res.json();
    return ((Date.now() - started) / 1000).toFixed(1);
  } catch (e) {
    throw new Error(e.name === "AbortError"
      ? `${LIMIT}초 동안 응답이 없어 멈췄습니다. "모델 목록 불러오기"로 키가 맞는지 확인하고, 목록에 있는 다른 모델로 바꿔 보세요.`
      : e.message);
  } finally {
    clearInterval(tick);
    clearTimeout(timer);
  }
}

// 기사 하나 분석용 모델과 비교용 모델을 차례로 테스트
async function test() {
  const c = current();
  const jobs = [["기사 하나 분석", c.effModel]];
  if (c.effCompare !== c.effModel) jobs.push(["비교", c.effCompare]);
  let done = "";
  for (const [label, model] of jobs) {
    try {
      const sec = await testOne(c, model, label, done);
      done += `✔ ${label}: ${model} 연결됨 (${sec}초)\n`;
    } catch (e) {
      status(`${done}✘ ${label}: ${model} 실패 — ${e.message}`, "err");
      return;
    }
  }
  status(done.trim(), "ok");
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
