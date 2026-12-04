// 크롬 확장 background/service-worker.js 를 고치지 않고 Node에서 그대로 불러 정확도·속도를 잰다.
// chrome.* 만 가짜로 넣는다. 팀 예시에서는 시험 사건(testset.json exclude_basefacts)을 뺀다 (누수 방지).
//
// 사용:
//   node run_eval.cjs --mode single  [--model gemini-3.5-flash-lite] [--limit N] [--mock] [--gap 4500]
//   node run_eval.cjs --mode cluster [--model gemini-3.5-flash]      [--limit N] [--mock] [--gap 8000]
// API 키: 저장소 맨 위 .env 의 GEMINI_API_KEY (git 제외됨) 또는 환경 변수.
// 결과: results/<mode>_<model>.jsonl (한 줄 = 한 호출). 이미 있는 id는 건너뛰므로 끊겨도 다시 돌리면 이어 간다.

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const HERE = __dirname;
const EXT = path.resolve(HERE, "../../extension");
const REPO = path.resolve(HERE, "../../../..");

const args = Object.fromEntries(
  process.argv.slice(2).reduce((acc, a, i, arr) => {
    if (a.startsWith("--")) acc.push([a.slice(2), arr[i + 1] && !arr[i + 1].startsWith("--") ? arr[i + 1] : true]);
    return acc;
  }, [])
);
const MODE = args.mode || "single";
const MOCK = !!args.mock;
const LIMIT = args.limit ? Number(args.limit) : Infinity;

function loadKey() {
  if (process.env.GEMINI_API_KEY) return process.env.GEMINI_API_KEY.trim();
  const p = path.join(REPO, ".env");
  if (!fs.existsSync(p)) return "";
  const m = /^\s*GEMINI_API_KEY\s*=\s*"?([^"\r\n]+)"?/m.exec(fs.readFileSync(p, "utf8"));
  return m ? m[1].trim() : "";
}

const testset = JSON.parse(fs.readFileSync(path.join(HERE, "testset.json"), "utf8"));
const exclude = new Set(testset.exclude_basefacts);

// ───── 가짜 chrome ─────
const store = {};
const apiKey = MOCK ? "mock" : loadKey();
if (!apiKey) {
  console.error("GEMINI_API_KEY 가 없습니다. 저장소 맨 위 .env 에 GEMINI_API_KEY=... 한 줄을 넣어 주세요.");
  process.exit(1);
}
store.settings = { provider: "gemini", apiKey, ...(args.model ? (MODE === "single" ? { model: args.model } : { compareModel: args.model }) : {}) };
const chrome = {
  storage: {
    local: {
      get: async (k) => (typeof k === "string" ? { [k]: store[k] } : {}),
      set: async () => {}, // 캐시는 쓰지 않는다 (매번 새로 호출)
    },
    session: { get: async () => ({}), set: async () => {} },
  },
  runtime: { getURL: (p) => "ext://" + p, onMessage: { addListener() {} }, openOptionsPage() {} },
};

// ───── fetch: 확장 파일은 디스크에서, LLM 호출은 시간·토큰 기록 ─────
let lastCall = null;
function fileResponse(p) {
  let text = fs.readFileSync(path.join(EXT, p), "utf8");
  if (p === "prompt/examples.json") {
    const d = JSON.parse(text);
    const before = d.examples.length;
    d.examples = d.examples.filter((e) => !exclude.has(e.b));
    console.log(`예시 ${before}건 중 시험 사건 ${before - d.examples.length}건 뺌 → ${d.examples.length}건`);
    text = JSON.stringify(d);
  }
  return { ok: true, status: 200, text: async () => text, json: async () => JSON.parse(text) };
}

const FRAMES = ["사실 전달", "갈등", "원인·책임", "부정 결과·우려", "긍정 성과", "대응·조치", "기타"];
function mockReply(body) {
  const user = body.messages[1].content;
  const ids = [...user.matchAll(/^(h\d+)\t/gm)].map((m) => m[1]);
  const keys = ids.length ? ids : ["t"];
  return JSON.stringify({
    basefacts: "가짜", policy_event: false,
    labels: keys.map((id, i) => ({ id, leftover: "", main: FRAMES[i % 6], main_evidence: "", sub: "", sub_evidence: "" })),
  });
}

async function fakeFetch(url, opts = {}) {
  if (String(url).startsWith("ext://")) return fileResponse(String(url).slice(6));
  const body = JSON.parse(opts.body);
  const promptChars = body.messages.reduce((n, m) => n + m.content.length, 0);
  const t0 = performance.now();
  if (MOCK) {
    lastCall = { ms: 0, promptChars, usage: null, status: 200 };
    const content = mockReply(body);
    return { ok: true, status: 200, json: async () => ({ choices: [{ message: { content } }] }), text: async () => "" };
  }
  const res = await fetch(url, opts);
  const ms = performance.now() - t0;
  const raw = await res.text();
  let usage = null;
  try { usage = JSON.parse(raw).usage || null; } catch (_) {}
  (lastCall = lastCall && lastCall.pending ? lastCall : { attempts: [] }).attempts.push({ status: res.status, ms });
  Object.assign(lastCall, { ms: (lastCall.ms || 0) + ms, promptChars, usage, status: res.status, pending: true });
  return { ok: res.ok, status: res.status, text: async () => raw, json: async () => JSON.parse(raw) };
}

// ───── service-worker.js 그대로 실행 ─────
const ctx = vm.createContext({
  chrome, fetch: fakeFetch, importScripts() {}, console, crypto: globalThis.crypto, TextEncoder,
  AbortController, setTimeout, clearTimeout, performance, URL,
});
const sw = fs.readFileSync(path.join(EXT, "background/service-worker.js"), "utf8");
vm.runInContext(sw + "\n;globalThis.__api = { analyzeHeadline, analyzeCluster, getExamples, pickExamples, getSettings };", ctx, { filename: "service-worker.js" });
const api = ctx.__api;

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  const settings = await api.getSettings();
  const model = MODE === "single" ? settings.model : settings.compareModel;
  const outDir = path.join(HERE, "results");
  fs.mkdirSync(outDir, { recursive: true });
  const outFile = path.join(outDir, `${MODE}_${MOCK ? "mock" : model}.jsonl`);
  const done = new Set(fs.existsSync(outFile) ? fs.readFileSync(outFile, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)).filter((r) => !r.error).map((r) => r.id) : []);
  const gap = Number(args.gap || (MODE === "single" ? 4500 : 8000)); // 무료 티어 분당 요청 한도 맞추기

  // 예시 고르기 속도 (LLM과 상관없는 확장 안 계산)
  const ex = await api.getExamples();
  const tp = performance.now();
  for (const s of testset.single.slice(0, 50)) api.pickExamples(ex, [s.title]);
  const pickSingleMs = (performance.now() - tp) / 50;
  const tc = performance.now();
  api.pickExamples(ex, testset.clusters[0].headlines.map((h) => h.title));
  console.log(`예시 고르기: 기사 하나 ${pickSingleMs.toFixed(1)}ms, 묶음 ${testset.clusters[0].headlines.length}건 ${(performance.now() - tc).toFixed(0)}ms`);
  console.log(`모드 ${MODE}, 모델 ${MOCK ? "mock" : model}, 결과 → ${path.relative(HERE, outFile)} (이미 ${done.size}건)`);

  const items = MODE === "single" ? testset.single : testset.clusters.map((c) => ({ ...c, id: c.event }));
  let n = 0;
  for (const it of items) {
    if (n >= LIMIT) break;
    if (done.has(it.id)) continue;
    n++;
    lastCall = null;
    const t0 = performance.now();
    let rec;
    try {
      if (MODE === "single") {
        const r = await api.analyzeHeadline({ cluster: null, target: { id: it.id, title: it.title }, context: it.context, force: true });
        rec = { id: it.id, set: it.set, title: it.title, gold: it.gold, pred: r.label && r.label.main, sub: r.label && r.label.sub,
          evidence: r.label && r.label.mainEvidence, leftover: r.label && r.label.leftover, warnings: r.label ? r.label.warnings : [], problems: r.problems,
          basefacts: r.basefacts, examples: r.exampleCount };
      } else {
        const r = await api.analyzeCluster({ cluster: { clusterId: it.id, title: "관련 뉴스" }, headlines: it.headlines.map((h) => ({ id: h.id, title: h.title })), force: true });
        rec = { id: it.id, basefacts: r.basefacts, problems: r.problems, examples: r.exampleCount,
          labels: it.headlines.map((h) => ({ id: h.id, title: h.title, gold: h.gold, pred: r.labels[h.id] ? r.labels[h.id].main : null, warnings: r.labels[h.id] ? r.labels[h.id].warnings : [] })) };
      }
    } catch (e) {
      rec = { id: it.id, error: String(e.message || e) };
    }
    Object.assign(rec, { model: MOCK ? "mock" : model, totalMs: Math.round(performance.now() - t0), llmMs: lastCall ? Math.round(lastCall.ms) : null,
      attempts: lastCall ? lastCall.attempts : null, promptChars: lastCall ? lastCall.promptChars : null, usage: lastCall ? lastCall.usage : null });
    fs.appendFileSync(outFile, JSON.stringify(rec) + "\n");
    const show = rec.error ? `오류: ${rec.error.slice(0, 120)}` : MODE === "single" ? `${rec.pred} (정답 ${it.gold.silver})` : `${rec.labels.filter((l) => l.pred === l.gold.silver).length}/${rec.labels.length} 일치`;
    console.log(`[${n}] ${it.id} ${(rec.totalMs / 1000).toFixed(1)}s ${show}`);
    if (rec.error && /429/.test(rec.error)) { console.log("한도 초과 → 60초 쉼"); await sleep(60000); }
    else if (!MOCK) await sleep(gap);
  }
}
main().catch((e) => { console.error(e); process.exit(1); });
