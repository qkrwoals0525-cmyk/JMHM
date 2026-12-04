// 사건 묶음 하나를 무료 LLM에 보내 기본 사실과 v3 프레임을 받는다.
// LLM은 OpenAI 호환 주소면 무엇이든 쓴다 (Gemini 무료 티어, Ollama 로컬 등).
// 라벨링 규칙은 prompt/codebook.md (docs/codebook.md 복사본, D-003)만 쓴다.

importScripts("related.js"); // 네이버 검색으로 같은 사건 기사 찾기

const FRAMES = ["사실 전달", "갈등", "원인·책임", "부정 결과·우려", "긍정 성과", "대응·조치", "기타"];
// 프롬프트를 바꾸면 올린다 (캐시된 옛 결과를 쓰지 않도록)
const PROMPT_VERSION = "p5"; // 코드북 v5.1·8주 예시로 바뀜 (옛 저장 결과 무효)
const MAX_HEADLINES = 100; // 무료 한도와 응답 길이를 생각한 상한 (넘으면 패널에 안내)

const PROVIDERS = {
  // model: 기사 하나 분석 (자주 누름 → 가볍고 한도 넉넉한 모델)
  // compareModel: 다른 언론사와 비교 (가끔 누름, 여러 건을 한 번에 판단 → 한 단계 큰 모델)
  gemini: { baseUrl: "https://generativelanguage.googleapis.com/v1beta/openai", model: "gemini-3.5-flash-lite", compareModel: "gemini-3.5-flash", needsKey: true },
  ollama: { baseUrl: "http://localhost:11434/v1", model: "qwen2.5:7b", compareModel: "", needsKey: false },
  custom: { baseUrl: "", model: "", compareModel: "", needsKey: false },
};

async function getSettings() {
  const { settings } = await chrome.storage.local.get("settings");
  const s = { provider: "gemini", apiKey: "", baseUrl: "", model: "", compareModel: "", naverId: "", naverSecret: "", ...(settings || {}) };
  const d = PROVIDERS[s.provider] || PROVIDERS.custom;
  const model = s.model || d.model;
  // 비교용 모델을 비우면 그 LLM의 기본 비교 모델, 그것도 없으면 위 모델을 그대로 쓴다
  const compareModel = s.compareModel || d.compareModel || model;
  return { ...s, baseUrl: (s.baseUrl || d.baseUrl).replace(/\/+$/, ""), model, compareModel, needsKey: d.needsKey };
}

let codebookCache = null;
async function getCodebook() {
  if (!codebookCache) {
    const text = await (await fetch(chrome.runtime.getURL("prompt/codebook.md"))).text();
    const m = /^#.*\((v\d+(?:\.\d+)?)\)/m.exec(text);
    codebookCache = { text, version: m ? m[1] : "v?" };
  }
  return codebookCache;
}

// ───────── 팀 라벨 예시 (few-shot) ─────────
// prompt/examples.json 은 scripts/build_extension_examples.py 가 팀 라벨에서 만든다.
// 규칙은 코드북 하나뿐이고(D-003), 예시는 팀이 그 규칙을 어떻게 적용했는지 보여 주는 참고 자료다.
const EX_SIMILAR = 6;   // 글자가 비슷한 예시 수
const EX_MAX = 12;      // 프레임별 보충까지 합친 최대 수

let examplesCache = null;
async function getExamples() {
  if (!examplesCache) {
    try {
      const data = await (await fetch(chrome.runtime.getURL("prompt/examples.json"))).json();
      const list = (data.examples || []).map((e) => ({ ...e, grams: bigrams(e.t) }));
      // 흔한 글자 묶음("대통", "통령", "나왔")은 덜, 드문 묶음("착공", "개각")은 더 치도록 IDF
      const df = new Map();
      for (const e of list) for (const g of e.grams) df.set(g, (df.get(g) || 0) + 1);
      const idf = new Map();
      for (const [g, n] of df) idf.set(g, Math.log((1 + list.length) / (1 + n)) + 1);
      examplesCache = { list, idf, count: list.length, version: `${data.codebook || "v?"}-${list.length}` };
      for (const e of list) e.norm = gramNorm(e.grams, idf);
    } catch (e) {
      console.warn("examples.json 을 읽지 못해 예시 없이 분석합니다", e);
      examplesCache = { list: [], count: 0, version: "none" };
    }
  }
  return examplesCache;
}

// 공백·기호를 뺀 글자 2개씩 묶음 (한국어 제목 유사도에 충분히 쓸 만함)
function bigrams(text) {
  // 숫자는 뺀다 ("2028년", "247만장" 같은 수치가 겹친다고 비슷한 제목이 되지는 않음)
  const s = String(text).replace(/[\s\p{P}\p{S}\p{N}]/gu, "");
  const set = new Set();
  for (let i = 0; i < s.length - 1; i++) set.add(s.slice(i, i + 2));
  return set;
}

// IDF 가중 코사인 (idf가 없으면 모든 묶음 가중치 1)
const gw = (g, idf) => (idf && idf.get(g)) || (idf ? Math.log(1 + (idf.size || 1)) + 1 : 1); // 예시에 없던 묶음은 가장 드문 것으로
function gramNorm(set, idf) {
  let s = 0;
  for (const g of set) { const w = gw(g, idf); s += w * w; }
  return Math.sqrt(s);
}
function similarity(a, b, idf, na, nb) {
  if (!a.size || !b.size) return 0;
  let n = 0;
  for (const g of a) if (b.has(g)) { const w = gw(g, idf); n += w * w; }
  return n / ((na || gramNorm(a, idf)) * (nb || gramNorm(b, idf)));
}

// 분석할 제목들과 비슷한 예시 + 빠진 프레임마다 가장 비슷한 예시 1개 (사실 전달로만 몰리지 않게)
function pickExamples(examples, titles) {
  if (!examples.list.length) return [];
  const idf = examples.idf;
  const targets = titles.map(bigrams).map((g) => ({ g, n: gramNorm(g, idf) }));
  const own = new Set(titles);
  const scored = examples.list
    .filter((e) => !own.has(e.t))
    .map((e) => ({ e, score: Math.max(...targets.map((t) => similarity(t.g, e.grams, idf, t.n, e.norm))) }))
    .sort((a, b) => b.score - a.score);
  // 한 사건(같은 기본 사실)의 예시가 몰리지 않게 사건당 2건까지,
  // 팀 라벨의 절반이 사실 전달이라 비슷한 예시가 사실 전달로만 채워지지 않게 3건까지
  const perEvent = new Map();
  const picked = [];
  let facts = 0;
  for (const { e } of scored) {
    if (picked.length >= EX_SIMILAR) break;
    const n = perEvent.get(e.b) || 0;
    if (n >= 2) continue;
    if (e.m === "사실 전달" && facts >= 3) continue;
    perEvent.set(e.b, n + 1);
    if (e.m === "사실 전달") facts++;
    picked.push(e);
  }
  for (const f of FRAMES.filter((f) => f !== "기타")) {
    if (picked.length >= EX_MAX) break;
    if (picked.some((e) => e.m === f)) continue;
    const best = scored.find((x) => x.e.m === f);
    if (best) picked.push(best.e);
  }
  return picked;
}

function examplesBlock(picked) {
  if (!picked.length) return [];
  return [
    "",
    `팀 라벨 예시 ${picked.length}건 (같은 코드북으로 팀이 붙인 파일럿 라벨. 판단 방식을 맞추는 참고용이고, 규칙은 코드북을 따른다. 예시의 사건과 지금 사건은 다르다):`,
    ...picked.map((e) => {
      const main = e.me ? `${e.m} (근거: ${e.me})` : e.m;
      const sub = e.s ? ` / 서브: ${e.s}${e.se ? ` (근거: ${e.se})` : ""}` : "";
      return `- 기본 사실: ${e.b} | 제목: ${e.t} → 메인: ${main}${sub}`;
    }),
  ];
}

function systemMessage(codebook) {
  return [
    "너는 뉴스 헤드라인 프레임 라벨러다. 아래 코드북이 유일한 규칙이다. 코드북에 없는 규칙을 만들지 않는다.",
    "언론사 정보는 주어지지 않는다. 제목과 기본 사실만 보고 판단한다 (코드북 추가 규칙 4).",
    "",
    "===== 코드북 시작 =====",
    codebook.text,
    "===== 코드북 끝 =====",
  ].join("\n");
}

const BASEFACT_STEP = [
  "1. 같은 사건 제목들이 공통으로 담은 기본 사실(누가, 무엇을, 수치)을 한 문장으로 쓴다. 평가하는 말은 넣지 않는다.",
  "   사건 자체가 어떤 문제에 대한 대책 발표면 policy_event를 true로 하고 기본 사실 끝에 \"(대책 발표 사건)\"을 붙인다.",
];
const LABEL_STEPS = [
  "2. 라벨을 붙일 제목마다 코드북의 판단 절차를 단계별로 밟는다.",
  "   (1) 기본 사실에 해당하는 말을 지우고, 남는 표현을 제목에서 글자 그대로 leftover에 적는다. 여러 개면 \" / \"로 구분하고, 정말 없을 때만 빈 문자열.",
  "       말머리([속보] 등)와 코드북 추가 규칙 2의 표현(걸린 기간, 답 없는 질문)은 남는 표현이 아니다.",
  "   (2) leftover의 표현마다 어느 프레임인지 보고, 판단 절차 3단계대로 메인 프레임, 메인 근거, (필요할 때만) 서브 프레임, 서브 근거를 정한다.",
  "   (3) leftover가 비어 있지 않은데 메인을 사실 전달로 정했다면, 그 표현이 정말 어느 프레임에도 해당하지 않는지 코드북 단서 표현과 보정용 예시로 한 번 더 확인한다.",
  `   프레임 이름은 다음 중 하나를 글자 그대로 쓴다: ${FRAMES.join(", ")}`,
  "   코드북의 \"제외\"(해설 기사, 사건과 관계없는 제목)는 데이터를 정리할 때 쓰는 규칙이라 여기서는 쓰지 않는다. 그런 제목도 위 프레임 중 하나를 붙인다.",
  "   근거는 제목에서 글자 그대로 옮긴다. 여러 개면 \" / \"로 구분한다. 메인이 사실 전달이면 근거는 빈 문자열.",
  "   서브가 없으면 sub와 sub_evidence는 빈 문자열.",
];
const clusterNote = (cluster) => cluster && cluster.title && cluster.title !== "관련 뉴스"
  ? `(네이버가 붙인 묶음 이름: "${cluster.title}" — 네이버의 표현이므로 기본 사실로 그대로 쓰지 말고 참고만 한다)` : "";

// 묶음 전체: 모든 제목에 라벨
function buildMessages(codebook, cluster, headlines, picked = []) {
  const user = [
    `아래는 같은 사건을 다룬 헤드라인 ${headlines.length}건이다.`,
    clusterNote(cluster),
    ...examplesBlock(picked),
    "",
    "할 일:",
    ...BASEFACT_STEP,
    ...LABEL_STEPS,
    "",
    "JSON 하나만 출력한다. 다른 글은 쓰지 않는다. 형식:",
    '{"basefacts":"...","policy_event":false,"labels":[{"id":"h1","leftover":"...","main":"...","main_evidence":"...","sub":"","sub_evidence":""}]}',
    "labels에는 아래 모든 id가 정확히 한 번씩 들어가야 한다.",
    "",
    "헤드라인 (id<TAB>제목):",
    ...headlines.map((h) => `${h.key}\t${h.title}`),
  ].filter((x) => x !== "").join("\n");
  return [{ role: "system", content: systemMessage(codebook) }, { role: "user", content: user }];
}

// 기사 하나: 같은 사건 제목들은 기본 사실을 정하는 참고용, 라벨은 대상 제목 하나만 (출력이 짧아 빠르다)
function buildSingleMessages(codebook, cluster, target, context, picked = []) {
  const user = [
    context.length
      ? `라벨을 붙일 제목은 하나다. 아래 '같은 사건의 다른 제목' ${context.length}건은 기본 사실을 정하는 데만 참고하고, 라벨은 붙이지 않는다.`
      : "라벨을 붙일 제목은 하나다. 같은 사건의 다른 제목이 없으니 기본 사실은 이 제목에서 평가하는 말을 뺀 사실(누가, 무엇을, 수치)로 추정한다.",
    clusterNote(cluster),
    ...examplesBlock(picked),
    "",
    "할 일:",
    ...BASEFACT_STEP,
    ...LABEL_STEPS,
    "",
    "JSON 하나만 출력한다. 다른 글은 쓰지 않는다. 형식:",
    '{"basefacts":"...","policy_event":false,"labels":[{"id":"t","leftover":"...","main":"...","main_evidence":"...","sub":"","sub_evidence":""}]}',
    "labels에는 id \"t\" 하나만 넣는다.",
    "",
    `라벨을 붙일 제목 (id t): ${target.title}`,
    ...(context.length ? ["", "같은 사건의 다른 제목 (참고용):", ...context.map((t) => `- ${t}`)] : []),
  ].filter((x) => x !== "").join("\n");
  return [{ role: "system", content: systemMessage(codebook) }, { role: "user", content: user }];
}

function extractJson(text) {
  const cleaned = text.replace(/^\s*```(?:json)?/i, "").replace(/```\s*$/, "").trim();
  try { return JSON.parse(cleaned); } catch (_) {}
  const a = cleaned.indexOf("{"), b = cleaned.lastIndexOf("}");
  if (a >= 0 && b > a) { try { return JSON.parse(cleaned.slice(a, b + 1)); } catch (_) {} }
  // 문법이 깨진 응답 (제목 속 따옴표를 이스케이프하지 않음, 중간에 끊김 등) → 항목 이름을 기준으로 값을 하나씩 살린다
  const salvaged = salvageJson(cleaned);
  if (salvaged.labels.length) return salvaged;
  throw new Error("LLM 응답의 형식이 깨져 읽지 못했습니다. \"다시 시도\"를 누르거나 다른 모델로 바꿔 보세요.");
}

// 응답 형식의 키 이름이 정해져 있으니, 다음 키가 나오기 직전까지를 값으로 본다
const LABEL_KEYS = ["id", "leftover", "main", "main_evidence", "sub", "sub_evidence"];
function salvageJson(text) {
  const next = `(?=\\s*,\\s*"(?:${LABEL_KEYS.join("|")}|basefacts|policy_event|labels)"\\s*:|\\s*\\}|\\s*$)`;
  const str = (src, key) => {
    const m = new RegExp(`"${key}"\\s*:\\s*"([\\s\\S]*?)"${next}`).exec(src);
    return m ? m[1].replace(/\\"/g, '"').replace(/\\n/g, " ").trim() : undefined;
  };
  const head = text.split(/"labels"\s*:/)[0];
  const labels = [];
  // 항목마다 {"id": ... } 로 시작하므로 그 위치로 자른다
  const parts = text.split(/\{\s*(?="id"\s*:)/).slice(1);
  for (const part of parts) {
    const item = {};
    for (const k of LABEL_KEYS) { const v = str(part, k); if (v !== undefined) item[k] = v; }
    if (item.id && item.main) labels.push(item);
  }
  return {
    basefacts: str(head, "basefacts") || "",
    policy_event: /"policy_event"\s*:\s*true/.test(head),
    labels,
    repaired: true,
  };
}

// LLM 호출 + 읽기. 하나도 못 읽으면 한 번 더 요청한다
async function askLLM(settings, messages) {
  try {
    return extractJson(await callLLM(settings, messages));
  } catch (e) {
    if (!/형식이 깨져|JSON/.test(e.message)) throw e;
    return extractJson(await callLLM(settings, messages));
  }
}

const NORMALIZE = { "원인/책임": "원인·책임", "원인ㆍ책임": "원인·책임", "원인 책임": "원인·책임", "대응/조치": "대응·조치", "대응ㆍ조치": "대응·조치", "부정 결과/우려": "부정 결과·우려", "부정결과·우려": "부정 결과·우려", "사실전달": "사실 전달", "긍정성과": "긍정 성과" };
const normFrame = (f) => { const t = String(f || "").trim(); return NORMALIZE[t] || t; };

// 응답 검사: 프레임 이름, 빠진 제목, 근거가 제목에 그대로 있는지
function validate(parsed, headlines) {
  const byKey = new Map(headlines.map((h) => [h.key, h]));
  const labels = {};
  const problems = [];
  for (const l of parsed.labels || []) {
    const h = byKey.get(String(l.id));
    if (!h) continue;
    const main = normFrame(l.main);
    const sub = normFrame(l.sub);
    const item = {
      main: FRAMES.includes(main) ? main : null,
      mainEvidence: String(l.main_evidence || "").trim(),
      sub: sub && FRAMES.includes(sub) && sub !== main ? sub : "",
      subEvidence: String(l.sub_evidence || "").trim(),
      leftover: String(l.leftover || "").trim(),
      warnings: [],
    };
    if (!item.main) item.warnings.push(`알 수 없는 프레임 "${l.main}"`);
    for (const ev of [item.mainEvidence, item.subEvidence]) {
      for (const piece of ev.split(" / ").map((x) => x.trim()).filter(Boolean)) {
        if (!h.title.includes(piece)) item.warnings.push(`근거 "${piece}"가 제목에 그대로 없음`);
      }
    }
    labels[h.id] = item;
  }
  const missing = headlines.filter((h) => !labels[h.id]).length;
  if (missing) problems.push(`${missing}건은 응답에 없음`);
  return { labels, problems };
}

async function callLLM(settings, messages) {
  if (!settings.baseUrl || !settings.model) throw new Error("설정에서 LLM 주소와 모델을 정해 주세요");
  if (settings.needsKey && !settings.apiKey) throw new Error("설정에서 API 키를 넣어 주세요 (Gemini 무료 키: aistudio.google.com)");
  const headers = { "Content-Type": "application/json" };
  if (settings.apiKey) headers.Authorization = `Bearer ${settings.apiKey}`;
  const body = { model: settings.model, messages, temperature: 0, response_format: { type: "json_object" } };

  // 응답 없이 걸려 있으면 패널이 영원히 "분석 중"에 머무르므로 시간 제한을 둔다
  const post = async () => {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 120 * 1000);
    try {
      return await fetch(`${settings.baseUrl}/chat/completions`, { method: "POST", headers, body: JSON.stringify(body), signal: ctrl.signal });
    } catch (e) {
      if (e.name === "AbortError") throw new Error(`120초 동안 LLM 응답이 없습니다 (${settings.model}). 설정에서 연결 테스트를 해 보거나 다른 모델로 바꿔 보세요.`);
      throw e;
    } finally {
      clearTimeout(timer);
    }
  };
  let res = await post();
  if (res.status === 400) {
    // JSON 모드를 지원하지 않는 서버도 있어서 한 번은 빼고 다시 시도
    delete body.response_format;
    res = await post();
  }
  if (!res.ok) {
    const detail = (await res.text()).slice(0, 300);
    if (res.status === 429) throw new Error(`무료 한도를 넘었습니다 (429). 잠시 뒤 다시 시도하세요. ${detail}`);
    if (res.status === 401 || res.status === 403) throw new Error(`API 키가 거부됐습니다 (${res.status}). ${detail}`);
    throw new Error(`LLM 호출 실패 (${res.status}) ${detail}`);
  }
  const data = await res.json();
  const text = data.choices && data.choices[0] && data.choices[0].message && data.choices[0].message.content;
  if (!text) throw new Error("LLM 응답이 비어 있습니다");
  return text;
}

async function hashKey(parts) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(parts.join("|")));
  return Array.from(new Uint8Array(buf)).slice(0, 12).map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function analyzeCluster({ cluster, headlines, force, model }) {
  const base = await getSettings();
  const settings = { ...base, model: model || base.compareModel }; // 비교는 비교용 모델 (패널에서 고르면 그 모델)
  const codebook = await getCodebook();
  const used = headlines.slice(0, MAX_HEADLINES).map((h, i) => ({ ...h, key: `h${i + 1}` }));
  const ids = used.map((h) => h.id).sort();
  const examples = await getExamples();
  const cacheKey = "c_" + (await hashKey([PROMPT_VERSION, examples.version, settings.provider, settings.model, codebook.version, cluster.clusterId, ...ids]));

  if (!force) {
    const hit = (await chrome.storage.local.get(cacheKey))[cacheKey];
    if (hit) return { ...hit, cached: true };
  }

  const picked = pickExamples(examples, used.map((h) => h.title));
  const parsed = await askLLM(settings, buildMessages(codebook, cluster, used, picked));
  const { labels, problems } = validate(parsed, used);
  if (parsed.repaired) problems.unshift("응답 형식이 일부 깨져 읽을 수 있는 부분만 살림");
  const result = {
    basefacts: String(parsed.basefacts || "").trim(),
    policyEvent: !!parsed.policy_event,
    labels,
    problems,
    truncated: headlines.length > used.length ? headlines.length - used.length : 0,
    exampleCount: picked.length,
    model: settings.model,
    provider: settings.provider,
    codebookVersion: codebook.version,
    analyzedAt: new Date().toISOString(),
  };
  await chrome.storage.local.set({ [cacheKey]: result });
  return { ...result, cached: false };
}

const MAX_CONTEXT = 30; // 기본 사실 참고용 제목 수 (입력은 빨리 읽으므로 조금 넉넉히)

async function analyzeHeadline({ cluster, target, context, force, model }) {
  const base = await getSettings();
  const settings = model ? { ...base, model } : base;
  const codebook = await getCodebook();
  const ctx = [...new Set((context || []).filter((t) => t && t !== target.title))].slice(0, MAX_CONTEXT);
  const examples = await getExamples();
  const cacheKey = "s_" + (await hashKey([PROMPT_VERSION, examples.version, settings.provider, settings.model, codebook.version, target.id, String(ctx.length > 0)]));

  if (!force) {
    const hit = (await chrome.storage.local.get(cacheKey))[cacheKey];
    if (hit) return { ...hit, cached: true };
  }

  const picked = pickExamples(examples, [target.title]);
  const parsed = await askLLM(settings, buildSingleMessages(codebook, cluster, target, ctx, picked));
  const one = { ...target, key: "t" };
  const { labels, problems } = validate(parsed, [one]);
  const result = {
    basefacts: String(parsed.basefacts || "").trim(),
    policyEvent: !!parsed.policy_event,
    label: labels[target.id] || null,
    problems,
    contextCount: ctx.length,
    exampleCount: picked.length,
    model: settings.model,
    codebookVersion: codebook.version,
    analyzedAt: new Date().toISOString(),
  };
  await chrome.storage.local.set({ [cacheKey]: result });
  return { ...result, cached: false };
}

// 팀 언론사 분석 (prompt/outlets.json, scripts/build_extension_outlets.py 가 만든다).
// 화면에 "평소 이 언론사는 어떤가"를 보여 주는 데만 쓰고, LLM에는 보내지 않는다 (코드북 추가 규칙 4).
let outletsCache = null;
async function getOutletStats() {
  if (!outletsCache) {
    try {
      outletsCache = await (await fetch(chrome.runtime.getURL("prompt/outlets.json"))).json();
    } catch (e) {
      console.warn("outlets.json 을 읽지 못했습니다", e);
      outletsCache = { meta: null, outlets: {} };
    }
  }
  return outletsCache;
}

// 패널에서 고를 수 있는 모델: 설정의 두 모델 + 그 LLM의 기본 모델 + 설정 화면에서 "모델 목록 불러오기"로 받은 목록
async function listModelChoices() {
  const s = await getSettings();
  const d = PROVIDERS[s.provider] || PROVIDERS.custom;
  const { modelList } = await chrome.storage.local.get("modelList");
  const fromList = (modelList && modelList.provider === s.provider ? modelList.names : []) || [];
  const names = [s.model, s.compareModel, d.model, d.compareModel, ...fromList].filter(Boolean);
  return { single: s.model, compare: s.compareModel, models: [...new Set(names)] };
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg && msg.type === "analyzeHeadline") {
    analyzeHeadline(msg).then(
      (result) => sendResponse({ ok: true, result }),
      (err) => sendResponse({ ok: false, error: String(err && err.message ? err.message : err) })
    );
    return true;
  }
  if (msg && msg.type === "analyzeCluster") {
    analyzeCluster(msg).then(
      (result) => sendResponse({ ok: true, result }),
      (err) => sendResponse({ ok: false, error: String(err && err.message ? err.message : err) })
    );
    return true; // 비동기 응답
  }
  if (msg && msg.type === "listModels") {
    listModelChoices().then((result) => sendResponse({ ok: true, result }), (err) => sendResponse({ ok: false, error: String(err) }));
    return true;
  }
  if (msg && msg.type === "outletStats") {
    getOutletStats().then((result) => sendResponse({ ok: true, result }), (err) => sendResponse({ ok: false, error: String(err) }));
    return true;
  }
  if (msg && msg.type === "findRelated") {
    findRelated(msg).then(
      (result) => sendResponse({ ok: true, result }),
      (err) => sendResponse({ ok: false, error: String(err && err.message ? err.message : err) })
    );
    return true;
  }
  if (msg && msg.type === "learnPress") {
    learnPress(msg.pairs);
    return false;
  }
  if (msg && msg.type === "openOptions") {
    chrome.runtime.openOptionsPage();
  }
  return false;
});
