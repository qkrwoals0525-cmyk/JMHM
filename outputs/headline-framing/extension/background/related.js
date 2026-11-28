// 네이버가 사건 묶음을 붙이지 않은 기사도 "다른 언론사와 비교"를 할 수 있게,
// NAVER API HUB 뉴스 검색(네이버 클라우드, 현재 한시적 무료, 하루 25,000회)으로 같은 사건 기사를 찾는다.
// (옛 developers.naver.com 검색 API는 2026-07-31 신규 발급 종료 → API HUB로 옮김. 응답 형식은 같다)
//
// 1) 제목에서 핵심 단어를 뽑아 뉴스 검색 (최신순 100건. 관련도순은 예전 기사가 앞에 와서 최근 기사가 밀린다)
// 2) 최근 3일 안 기사만
// 3) 제목 글자 2~3개 묶음 TF-IDF 코사인 유사도로 같은 사건만 남긴다.
//    팀 cluster.py 와 같은 방식(char 2~3gram TF-IDF, 비슷한 기사끼리 잇기)이다.
//    다만 검색 결과 100건 안에서 IDF를 계산해 점수가 낮게 나오고 빅카인즈 키워드도 없어서 임계값을 낮췄다
//    (시험: 같은 사건 쌍 0.17~0.52, 다른 사건 쌍 0.07 이하).
//
// 결과는 네이버 묶음과 달리 "확장이 추정한" 같은 사건 기사다. 화면에도 그렇게 표시한다.

const NAVER_SEARCH = "https://naverapihub.apigw.ntruss.com/search/v1/news";
const RELATED_DIRECT = 0.2;   // 대상 제목과 직접 이만큼 비슷하면 같은 사건
const RELATED_CHAIN = 0.3;    // 이미 같은 사건으로 본 기사와 이만큼 비슷하면 잇기
const RELATED_HOPS = 2;       // 잇기는 두 단계까지만 (너무 멀리 번지지 않게)
const RELATED_DAYS = 3;
const RELATED_VERSION = "r3"; // 검색·묶는 방식이 바뀌면 올린다 (저장된 검색 결과 무효)

// 파일럿 12곳: 네이버 언론사 코드(oid)와 원문 도메인
const PILOT_OID = {
  "023": "조선일보", "025": "중앙일보", "020": "동아일보", "469": "한국일보", "032": "경향신문", "028": "한겨레",
  "009": "매일경제", "015": "한국경제", "056": "KBS", "214": "MBC", "055": "SBS", "052": "YTN",
};
const PILOT_DOMAIN = {
  "chosun.com": "조선일보", "joongang.co.kr": "중앙일보", "donga.com": "동아일보", "hankookilbo.com": "한국일보",
  "khan.co.kr": "경향신문", "hani.co.kr": "한겨레", "mk.co.kr": "매일경제", "hankyung.com": "한국경제",
  "kbs.co.kr": "KBS", "imbc.com": "MBC", "sbs.co.kr": "SBS", "ytn.co.kr": "YTN",
};

const STOP = new Set(["속보", "단독", "종합", "영상", "포토", "사진", "오늘", "내일", "어제", "올해", "이번", "관련", "가능", "전망", "예정", "위해", "대한", "통해", "이유", "무슨", "일이", "뉴스"]);
const JOSA = /(에서는|에서도|으로는|으로도|에게서|이라는|라는|이라고|라고|에서|에게|으로|부터|까지|조차|마저|처럼|보다|이나|에는|에도|과는|와는|은|는|이|가|을|를|에|의|로|와|과|도|만|나|서)$/;

function decodeEntities(s) {
  return String(s)
    .replace(/<\/?b>/g, "")
    .replace(/&#(\d+);/g, (_, n) => String.fromCharCode(Number(n)))
    .replace(/&quot;/g, '"').replace(/&apos;|&#39;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
}

// 따옴표 속 발언·평가는 언론사마다 다르게 옮겨서 검색을 너무 좁힌다 → 사건을 가리키는 바깥 단어로 검색
const QUOTED = /"[^"]*"|'[^']*'|“[^”]*”|‘[^’]*’|「[^」]*」|『[^』]*』/g;

// 제목 → 검색어 (핵심 단어 최대 n개). 따옴표 밖 단어가 3개 이상이면 그것만 쓴다
function searchKeywords(title, n = 4) {
  const base = String(title).replace(/\[[^\]]*\]|【[^】]*】|\([^)]*\)/g, " ");
  const outside = pickWords(base.replace(QUOTED, " "), n);
  return outside.length >= 3 ? outside : pickWords(base, n);
}

function pickWords(t, n) {
  const words = [];
  for (let w of t.split(/[^\p{L}\p{N}]+/u)) {
    if (!w || /^\p{N}/u.test(w)) continue;      // 숫자로 시작하는 말(수치)은 검색어에서 뺀다
    w = w.replace(JOSA, "");
    if (w.length < 2 || STOP.has(w) || words.includes(w)) continue;
    words.push(w);
    if (words.length >= n) break;
  }
  return words;
}

// 팀 cluster.py 의 clean() 과 같게: 괄호 말머리 빼고 기호는 공백
function cleanForSim(t) {
  return String(t).replace(/\[[^\]]*\]|<[^>]*>|【[^】]*】/g, "").replace(/[^\p{L}\p{N}\s%.]/gu, " ");
}

// char_wb 2~3gram (단어 경계 안에서)
function charGrams(t) {
  const out = [];
  for (const w of cleanForSim(t).split(/\s+/).filter(Boolean)) {
    const p = ` ${w} `;
    for (const k of [2, 3]) for (let i = 0; i + k <= p.length; i++) out.push(p.slice(i, i + k));
  }
  return out;
}

// 문서들(제목)로 TF-IDF(sublinear tf) 벡터를 만들고 정규화
function tfidfVectors(titles) {
  const docs = titles.map(charGrams);
  const df = new Map();
  for (const d of docs) for (const g of new Set(d)) df.set(g, (df.get(g) || 0) + 1);
  const N = docs.length;
  return docs.map((d) => {
    const tf = new Map();
    for (const g of d) tf.set(g, (tf.get(g) || 0) + 1);
    const v = new Map();
    let norm = 0;
    for (const [g, c] of tf) {
      const w = (1 + Math.log(c)) * (Math.log((1 + N) / (1 + df.get(g))) + 1);
      v.set(g, w); norm += w * w;
    }
    norm = Math.sqrt(norm) || 1;
    for (const [g, w] of v) v.set(g, w / norm);
    return v;
  });
}

function cosine(a, b) {
  if (a.size > b.size) [a, b] = [b, a];
  let s = 0;
  for (const [g, w] of a) { const x = b.get(g); if (x) s += w * x; }
  return s;
}

// 대상(0번)과 같은 사건인 제목 번호들
function sameEvent(titles) {
  const v = tfidfVectors(titles);
  const keep = new Set([0]);
  const score = titles.map((_, i) => (i === 0 ? 1 : cosine(v[0], v[i])));
  for (let i = 1; i < titles.length; i++) if (score[i] >= RELATED_DIRECT) keep.add(i);
  // 이미 같은 사건으로 본 기사와 비슷하면 잇기 (대상 제목과 표현이 많이 다른 기사도 잡도록)
  let frontier = [...keep];
  for (let hop = 0; hop < RELATED_HOPS && frontier.length; hop++) {
    const next = [];
    for (let i = 1; i < titles.length; i++) {
      if (!keep.has(i) && frontier.some((j) => cosine(v[j], v[i]) >= RELATED_CHAIN)) next.push(i);
    }
    next.forEach((i) => keep.add(i));
    frontier = next;
  }
  return { keep, score };
}

// 네이버 기사 주소 → 언론사 코드·기사 번호
function naverIds(link) {
  const m = /n\.news\.naver\.com\/(?:mnews\/)?article\/(\d+)\/(\d+)/.exec(link || "");
  return m ? { oid: m[1], aid: m[2] } : null;
}

function hostOf(url) {
  try { return new URL(url).hostname.replace(/^www\./, ""); } catch (_) { return ""; }
}

async function pressNames() {
  const { pressMap } = await chrome.storage.local.get("pressMap");
  return pressMap || {};
}

// 화면에서 본 (언론사 코드 → 이름)을 모아 둔다. 검색 결과에는 언론사 이름이 없어서.
async function learnPress(pairs) {
  const map = await pressNames();
  let changed = false;
  for (const [oid, name] of pairs || []) {
    if (oid && name && map[oid] !== name) { map[oid] = name; changed = true; }
  }
  if (changed) await chrome.storage.local.set({ pressMap: map });
}

async function naverSearch(settings, query) {
  const res = await fetch(`${NAVER_SEARCH}?query=${encodeURIComponent(query)}&display=100&sort=date`, {
    headers: { "X-NCP-APIGW-API-KEY-ID": settings.naverId, "X-NCP-APIGW-API-KEY": settings.naverSecret },
  });
  if (res.status === 401 || res.status === 403) throw new Error(`네이버 검색 키가 거부됐습니다 (${res.status}). 설정에서 API HUB Client ID·Secret과, Application에 "뉴스"가 선택돼 있는지 확인해 주세요.`);
  if (res.status === 429) throw new Error("네이버 검색 한도를 넘었습니다 (429). 내일 다시 시도하거나 API HUB 콘솔의 한도를 확인해 주세요.");
  if (!res.ok) throw new Error(`네이버 검색 실패 (${res.status}) ${(await res.text()).slice(0, 200)}`);
  return (await res.json()).items || [];
}

// target: { id, title, press, url }
async function findRelated({ target }) {
  const settings = await getSettings();
  if (!settings.naverId || !settings.naverSecret) return { headlines: [], reason: "nokey" };

  const cacheKey = `r_${RELATED_VERSION}_${target.id}`;
  const hit = (await chrome.storage.session.get(cacheKey))[cacheKey];
  if (hit) return hit;

  let words = searchKeywords(target.title);
  if (!words.length) return { headlines: [], reason: "noquery" };
  const since = Date.now() - RELATED_DAYS * 86400000;
  const recentOf = (list) => list.filter((it) => { const t = Date.parse(it.pubDate); return !Number.isFinite(t) || t >= since; }).length;
  let items = await naverSearch(settings, words.join(" "));
  // 최근 기사가 적으면 단어를 줄여 다시 (2단어까지)
  while (recentOf(items) < 20 && words.length > 2) {
    const shorter = words.slice(0, words.length - 1);
    const more = await naverSearch(settings, shorter.join(" "));
    if (recentOf(more) <= recentOf(items)) break;
    words = shorter; items = more;
  }

  const names = await pressNames();
  const seen = new Set([target.id]);
  const cands = [];
  for (const it of items) {
    const t = Date.parse(it.pubDate);
    if (Number.isFinite(t) && t < since) continue;
    const ids = naverIds(it.link);
    const id = ids ? `${ids.oid}_${ids.aid}` : it.originallink || it.link;
    if (seen.has(id)) continue;
    seen.add(id);
    const host = hostOf(it.originallink);
    const domainPilot = Object.keys(PILOT_DOMAIN).find((d) => host === d || host.endsWith("." + d));
    const press = (ids && (PILOT_OID[ids.oid] || names[ids.oid])) || (domainPilot && PILOT_DOMAIN[domainPilot]) || host || "알 수 없음";
    cands.push({
      id,
      title: decodeEntities(it.title),
      press,
      pilotPress: !!((ids && PILOT_OID[ids.oid]) || domainPilot),
      url: it.link || it.originallink,
    });
  }

  const titles = [target.title, ...cands.map((c) => c.title)];
  const { keep } = sameEvent(titles);
  const related = cands.filter((_, i) => keep.has(i + 1));
  const self = { id: target.id, title: target.title, press: target.press || "", pilotPress: !!target.pilotPress, url: target.url || "" };
  const result = { query: words.join(" "), searched: items.length, recent: cands.length, headlines: [self, ...related] };
  await chrome.storage.session.set({ [cacheKey]: result });
  return result;
}
