// 네이버 뉴스 화면에 버튼을 붙인다.
// 1) 기사마다 "프레임 분석": 그 기사 하나만 분석해 제목 아래 작은 상자로 보여 준다 (빠름).
//    같은 사건의 다른 제목은 기본 사실을 정하는 참고용으로만 LLM에 같이 보낸다.
// 2) 상자의 "다른 언론사와 비교" 또는 묶음 화면 제목 옆 "프레임 비교": 묶음의 주요 12곳(→ 선택 시 전체)을 분석해 옆 패널로 보여 준다.

(function () {
  const { parseHeadlines, parseClusterPage } = window.HFNaver;
  const TAG = "[헤드라인 프레임]";
  const RELOAD_MSG = "확장 프로그램이 새로 고쳐져서 이 탭과 연결이 끊겼어요.\n네이버 페이지를 새로고침(F5)한 뒤 다시 눌러 주세요.";
  // 화면 칩·상자는 Shadow DOM 밖이라 대시보드 라이트 모드 색을 직접 쓴다
  const FRAME_HEX = { "사실 전달": "#9a9ca1", "갈등": "#d9701f", "원인·책임": "#2f6fc9", "부정 결과·우려": "#c93a37", "긍정 성과": "#2a9d8f", "대응·조치": "#7e4fc0", "기타": "#c4c5c8" };

  const plain = (hs) => hs.map(({ element, ...h }) => h);
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const sw = (f) => `<i class="hf-sw" style="background:${FRAME_HEX[f] || "#c4c5c8"}"></i>`;

  // 네이버 CSS와 겹치지 않게 hf- 로 시작하는 이름만 쓴다
  function injectStyle() {
    if (document.getElementById("hf-style")) return;
    const st = document.createElement("style");
    st.id = "hf-style";
    st.textContent = `
      .hf-btn { margin-left:6px; padding:1px 7px; font:12px/18px sans-serif; border:1px solid #c9cbd0; border-radius:10px; background:#fff; color:#1d1f22; cursor:pointer; vertical-align:middle; }
      .hf-btn:hover { border-color:#686b70; }
      .hf-box { display:block; margin:6px 0 4px; padding:7px 10px; border:1px solid #e2e2dd; border-radius:6px; background:#fafaf8; color:#1d1f22; font:12px/1.55 system-ui, "Malgun Gothic", sans-serif; }
      .hf-box .hf-row { display:flex; align-items:center; gap:6px; flex-wrap:wrap; }
      .hf-box .hf-main { font-weight:700; font-size:13px; }
      .hf-box .hf-muted { color:#686b70; }
      .hf-box .hf-warn { color:#c93a37; }
      .hf-box .hf-sp { flex:1; }
      .hf-box .hf-x { border:none; background:none; color:#686b70; cursor:pointer; font-size:14px; line-height:1; padding:0 2px; }
      .hf-box .hf-act { margin:6px 0 0; padding:2px 9px; font:12px/18px sans-serif; border:1px solid #c9cbd0; border-radius:10px; background:#fff; color:#1d1f22; cursor:pointer; }
      .hf-sw { width:9px; height:9px; border-radius:2px; display:inline-block; flex:none; }
      .hf-spin { width:10px; height:10px; border-radius:50%; border:2px solid #e2e2dd; border-top-color:#2f6fc9; animation:hf-spin .8s linear infinite; display:inline-block; }
      .hf-chip { display:inline-flex; align-items:center; gap:4px; margin:2px 0 0; font:12px/18px sans-serif; color:#686b70; }
      @keyframes hf-spin { to { transform:rotate(360deg); } }
      @media (prefers-reduced-motion: reduce) { .hf-spin { animation:none; } }`;
    document.head.appendChild(st);
  }

  function makeButton(label, onClick, title) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "hf-btn";
    b.textContent = label;
    if (title) b.title = title;
    b.addEventListener("click", (e) => { e.preventDefault(); e.stopPropagation(); onClick(); });
    return b;
  }

  const MAX_PAGES = 5; // 네이버 묶음은 한 페이지 48건. 5페이지면 240건

  // 묶음 화면 첫 페이지 + "기사 더보기" 페이지를 받아 온다 (maxPages까지).
  // 더보기 주소: /section/template/SECTION_ARTICLE_LIST_FOR_CLUSTER?sid=&sid2=&cluid=&pageNo=&date=&next=<커서>
  // 응답 JSON의 renderedComponent 안 HTML에 다음 기사와 data-has-next / data-cursor 가 들어 있다 (2026-11-28 확인)
  async function fetchCluster(href, maxPages = MAX_PAGES) {
    const res = await fetch(href, { credentials: "include" });
    if (!res.ok) throw new Error(`묶음 화면을 받지 못했습니다 (${res.status})`);
    const doc = new DOMParser().parseFromString(await res.text(), "text/html");
    const cluster = parseClusterPage(doc);
    const headlines = plain(parseHeadlines(doc));
    const seen = new Set(headlines.map((h) => h.id));

    let meta = doc.querySelector(HFNaver.SELECTORS.clusterRoot);
    for (let page = 1; page < maxPages && meta && meta.dataset.hasNext === "true" && meta.dataset.cursor; page++) {
      const d = meta.dataset;
      const params = new URLSearchParams({ sid: d.sid || "", sid2: d.sid2 || "", cluid: d.cluid, pageNo: d.pageNo || String(page), date: d.date || "", next: d.cursor });
      const r = await fetch(`/section/template/SECTION_ARTICLE_LIST_FOR_CLUSTER?${params}`, { credentials: "include" });
      if (!r.ok) break;
      const json = await r.json();
      const html = Object.values((json && json.renderedComponent) || {}).join("");
      const more = new DOMParser().parseFromString(html, "text/html");
      const added = plain(parseHeadlines(more)).filter((h) => !seen.has(h.id));
      if (!added.length) break;
      added.forEach((h) => { seen.add(h.id); headlines.push(h); });
      meta = more.querySelector(HFNaver.SELECTORS.clusterRoot);
    }
    return { cluster, headlines };
  }

  // 백그라운드에 요청. 확장을 새로고침하면 이미 열린 탭의 옛 코드는 연결이 끊긴다 ("Extension context invalidated")
  function ask(msg, onOk, onErr) {
    if (!chrome.runtime || !chrome.runtime.id) return onErr(RELOAD_MSG, false);
    try {
      chrome.runtime.sendMessage(msg, (res) => {
        if (chrome.runtime.lastError) return onErr(/invalidated|Receiving end/i.test(chrome.runtime.lastError.message) ? RELOAD_MSG : `확장 프로그램 오류: ${chrome.runtime.lastError.message}`, false);
        if (!res || !res.ok) {
          const m = (res && res.error) || "알 수 없는 오류";
          return onErr(m, /설정|키|주소|모델|401|403/.test(m));
        }
        onOk(res.result);
      });
    } catch (e) {
      onErr(/invalidated/i.test(String(e && e.message)) ? RELOAD_MSG : String((e && e.message) || e), false);
    }
  }

  const askP = (msg) => new Promise((resolve, reject) =>
    ask(msg, resolve, (m, withSettings) => reject(Object.assign(new Error(m), { withSettings }))));

  // ───────── 사건 비교 (패널) ─────────
  let requestSeq = 0; // 나중에 보낸 요청만 화면에 반영 (범위를 바꿔 다시 누른 경우)

  // scope "pilot"(기본): 주요 12곳 기사만 LLM에 보낸다. "all": 묶음 전체
  // 패널 모델 선택에 쓸 목록 (설정의 모델 + 불러온 목록). 패널을 열 때마다 새로 받아 둔다
  let modelChoices = { models: [], compare: "" };
  const refreshModels = () => ask({ type: "listModels" }, (r) => { modelChoices = r; }, () => {});

  function analyze(cluster, allHeadlines, { scope = "pilot", force = false, onDone, model } = {}) {
    refreshModels();
    // 누른 기사(targetId)는 12곳이 아니어도 늘 포함
    const headlines = scope === "pilot" ? allHeadlines.filter((h) => h.pilotPress || h.id === cluster.targetId) : allHeadlines;
    const opts = {
      scope, total: allHeadlines.length,
      onScope: (next) => analyze(cluster, allHeadlines, { scope: next, onDone, model }),
      models: modelChoices.models, model: model || modelChoices.compare,
      onModel: (m) => analyze(cluster, allHeadlines, { scope, onDone, model: m }),
    };
    HFPanel.open(cluster, headlines, () => analyze(cluster, allHeadlines, { scope, force: true, onDone, model }), opts);
    if (!headlines.length) return HFPanel.showEmpty();
    const mine = ++requestSeq;
    ask({ type: "analyzeCluster", cluster, headlines, force, model },
      (result) => {
        if (mine !== requestSeq) return;
        console.debug(TAG, cluster.clusterId, result);
        HFPanel.showResult(result);
        if (onDone) onDone(result);
      },
      (m, withSettings) => { if (mine === requestSeq) HFPanel.showError(m, withSettings); });
  }

  // 묶음 전체를 받아 와서 비교 패널을 연다
  async function compareCluster(fallback, href, onDone) {
    HFPanel.open(fallback, [], null);
    try {
      const { cluster, headlines } = await fetchCluster(href);
      if (!headlines.length) throw new Error("묶음 화면에서 기사를 읽지 못했습니다 (네이버 화면 구조가 바뀌었을 수 있음)");
      analyze({ ...fallback, ...(cluster || {}), clusterId: fallback.clusterId }, headlines, { onDone });
    } catch (e) {
      HFPanel.showError(String(e.message || e));
    }
  }

  // 네이버 묶음이 없는 기사: 네이버 검색으로 같은 사건 기사를 찾아 비교 (확장이 추정한 묶음)
  async function compareRelated(h, getRelated) {
    const cluster = { clusterId: "r_" + h.id, title: h.title, source: "search", targetId: h.id };
    // 검색 결과가 바뀌면 분석도 새로 하도록 기사 목록이 캐시 키에 들어간다 (service-worker)
    HFPanel.open(cluster, [], null);
    try {
      const r = await getRelated();
      if (r.reason === "nokey") throw Object.assign(new Error("이 기사는 네이버가 사건 묶음을 붙이지 않았어요. 같은 사건 기사를 찾으려면 설정에서 네이버 검색 키(무료)를 넣어 주세요."), { withSettings: true });
      if (r.headlines.length < 2) throw new Error(`네이버 검색("${r.query || ""}")에서 같은 사건으로 보이는 다른 기사를 찾지 못했어요.`);
      cluster.search = { query: r.query, searched: r.searched, recent: r.recent, found: r.headlines.length - 1 };
      analyze(cluster, r.headlines);
    } catch (e) {
      HFPanel.showError(String(e.message || e), !!e.withSettings);
    }
  }

  // ───────── 기사 하나 분석 (제목 아래 상자) ─────────
  function boxFor(li) {
    let box = li.querySelector(".hf-box");
    if (!box) {
      box = document.createElement("div");
      box.className = "hf-box";
      const titleLink = li.querySelector(HFNaver.SELECTORS.titleLink);
      (titleLink || li.firstElementChild || li).after(box);
    }
    return box;
  }

  // getContext(): 같은 사건의 다른 기사 목록을 돌려준다 (없으면 [])
  async function analyzeOne(h, { getContext, compare, needKey, force = false }) {
    const li = h.element;
    const box = boxFor(li);
    const started = Date.now();
    let step = "같은 사건 기사 확인 중…";
    const paint = () => {
      if (!box.isConnected) return clearInterval(t);
      box.innerHTML = `<div class="hf-row"><span class="hf-spin"></span><span class="hf-muted">${step} ${Math.round((Date.now() - started) / 1000)}초</span></div>`;
    };
    const t = setInterval(paint, 1000);
    paint();

    let others = [];
    try { others = await getContext(); } catch (e) { console.debug(TAG, "같은 사건 기사를 못 받음", e); }
    const target = { id: h.id, title: h.title };
    // 기본 사실 참고용: 주요 12곳 제목을 앞에
    const context = [...others.filter((o) => o.pilotPress), ...others.filter((o) => !o.pilotPress)]
      .filter((o) => o.id !== h.id).map((o) => o.title);
    step = "프레임 분석 중…";
    paint();

    ask({ type: "analyzeHeadline", cluster: h.cluster || null, target, context, force },
      (r) => { clearInterval(t); renderBox(box, h, r, others, { getContext, compare, needKey }); },
      (m, withSettings) => {
        clearInterval(t);
        box.innerHTML = `<div class="hf-row"><span class="hf-warn">${esc(m).replace(/\n/g, "<br>")}</span><span class="hf-sp"></span><button class="hf-x" title="닫기">×</button></div>
          <div class="hf-row">${withSettings ? '<button class="hf-act" data-a="opts">설정 열기</button>' : ""}<button class="hf-act" data-a="retry">다시 시도</button></div>`;
        box.querySelector(".hf-x").onclick = () => box.remove();
        const o = box.querySelector('[data-a="opts"]'); if (o) o.onclick = () => chrome.runtime.sendMessage({ type: "openOptions" });
        box.querySelector('[data-a="retry"]').onclick = () => analyzeOne(h, { getContext, compare, needKey, force: true });
      });
  }

  function renderBox(box, h, r, others, ctx) {
    const l = r.label;
    const pilotN = others.filter((o) => o.pilotPress && o.id !== h.id).length;
    const main = l && l.main
      ? `${sw(l.main)}<span class="hf-main">${esc(l.main)}</span>${l.mainEvidence ? `<span class="hf-muted">· 근거 “${esc(l.mainEvidence)}”</span>` : ""}`
      : `<span class="hf-warn">판단하지 못했어요</span>`;
    const sub = l && l.sub ? `<div class="hf-row">${sw(l.sub)}<span>서브 ${esc(l.sub)}</span>${l.subEvidence ? `<span class="hf-muted">· “${esc(l.subEvidence)}”</span>` : ""}</div>` : "";
    const left = l && l.leftover ? `<div class="hf-muted">남는 표현: ${esc(l.leftover)}</div>` : "";
    const warn = l && l.warnings && l.warnings.length ? `<div class="hf-warn">⚠ ${esc(l.warnings.join(", "))}</div>` : "";
    const o = outletStats && outletStats.outlets && outletStats.outlets[h.press];
    const sgn = (x) => `${x > 0 ? "+" : x < 0 ? "−" : ""}${Math.abs(x).toFixed(1)}`;
    const pp = (x) => `${sgn(x)}%p`;
    const outlet = o
      ? `<div class="hf-muted" title="평가 = 메인 프레임이 사실 전달이 아닌 제목. 95% 구간이 0을 넘지 않을 때만 '더/덜 붙이는 편'. 제목 쓰는 방식 차이이지 정치 성향이 아니에요. 라벨은 언론사 이름을 보지 않고 붙였어요.">${esc(h.press)} 평소(팀 분석 ${outletStats.meta.weeks}주 ${o.n}건): 같은 사건 다른 언론사보다 평가를 ${
          o.tendency === "more" ? `<b>더 붙이는 편</b> (${pp(o.adj)}` : o.tendency === "less" ? `<b>덜 붙이는 편</b> (${pp(o.adj)}` : `붙이는 정도가 뚜렷하게 다르지 않음 (${pp(o.adj)}`
        }, 95% ${sgn(o.ci[0])} ~ ${sgn(o.ci[1])})</div>` : "";
    const facts = `<div class="hf-muted">기본 사실(추정${r.contextCount ? `, 같은 사건 ${r.contextCount}건 참고` : ", 다른 기사 없음"}): ${esc(r.basefacts || "-")}</div>`;
    const cmp = ctx.compare && others.length > 1
      ? `<button class="hf-act" data-a="cmp">다른 언론사와 비교${pilotN ? ` (주요 12곳 ${pilotN}건 더)` : ""}</button>`
      : ctx.needKey && ctx.needKey()
        ? `<button class="hf-act" data-a="key" title="네이버가 사건 묶음을 붙이지 않은 기사라, 같은 사건 기사를 찾으려면 네이버 검색 키가 필요해요">다른 언론사와 비교 (검색 키 필요)</button>` : "";
    box.innerHTML = `<div class="hf-row">${main}<span class="hf-sp"></span><button class="hf-x" title="닫기">×</button></div>
      ${sub}${left}${facts}${outlet}${warn}
      <div class="hf-row">${cmp}<button class="hf-act" data-a="redo" title="저장된 결과 대신 새로 분석">다시 분석</button><span class="hf-muted">${esc(r.model)}${r.exampleCount ? ` · 팀 예시 ${r.exampleCount}건 참고` : ""}${r.cached ? " · 저장된 결과" : ""} · 참고용</span></div>`;
    box.querySelector(".hf-x").onclick = () => box.remove();
    box.querySelector('[data-a="redo"]').onclick = () => analyzeOne(h, { ...ctx, force: true });
    const c = box.querySelector('[data-a="cmp"]'); if (c) c.onclick = ctx.compare;
    const k = box.querySelector('[data-a="key"]'); if (k) k.onclick = () => chrome.runtime.sendMessage({ type: "openOptions" });
  }

  // ───────── 화면별 버튼 ─────────
  function infoSlot(li) {
    return li.querySelector(".sa_text_info_left") || li.querySelector(".sa_text_info") || li.querySelector(HFNaver.SELECTORS.titleLink);
  }

  // 섹션 화면: 기사마다 "프레임 분석"
  function learnPress(hs) {
    const pairs = [...new Map(hs.map((h) => [h.id.split("_")[0], h.press])).entries()].filter(([o, p]) => /^\d+$/.test(o) && p);
    if (pairs.length && chrome.runtime && chrome.runtime.id) try { chrome.runtime.sendMessage({ type: "learnPress", pairs }); } catch (_) {}
  }

  let pressLearned = 0;
  function learnPressOnce() {
    const hs = HFNaver.parseHeadlines(document);
    if (hs.length > pressLearned) { pressLearned = hs.length; learnPress(hs); }
  }

  function decorateSection() {
    // 같은 기사가 숨김 카드(is_blind)로 한 번 더 있을 수 있어서 중복 제거 없이 카드마다 붙인다
    for (const li of document.querySelectorAll(HFNaver.SELECTORS.item)) {
      if (li.dataset.hfDone) continue;
      const h = HFNaver.parseItem(li);
      const slot = h && infoSlot(li);
      if (!h || !slot) continue;
      li.dataset.hfDone = "1";
      const fallback = h.clusterId ? { clusterId: h.clusterId, title: "", count: h.clusterSize } : null;
      h.cluster = fallback;
      if (h.clusterHref) {
        // 네이버 사건 묶음이 있는 기사 (헤드라인 뉴스)
        let ctxCache = null;
        const getContext = async () => {
          if (!ctxCache) ctxCache = fetchCluster(h.clusterHref, 1).then((r) => { if (r.cluster) Object.assign(fallback, r.cluster); return r.headlines; });
          return ctxCache;
        };
        slot.appendChild(makeButton("프레임 분석", () => analyzeOne(h, {
          getContext,
          compare: () => compareCluster({ ...fallback, title: fallback.title || h.title }, h.clusterHref),
        }), "이 기사 제목의 프레임을 분석해요"));
      } else {
        // 묶음이 없는 일반 기사: 네이버 검색으로 같은 사건 기사를 찾는다 (키가 있을 때)
        let relCache = null, noKey = false;
        const getRelated = () => {
          if (!relCache) {
            relCache = askP({ type: "findRelated", target: { id: h.id, title: h.title, press: h.press, pilotPress: h.pilotPress, url: h.url } })
              .then((r) => { noKey = r.reason === "nokey"; return r; });
            relCache.catch(() => { relCache = null; }); // 실패하면 다음에 다시 시도
          }
          return relCache;
        };
        const getContext = async () => (await getRelated()).headlines;
        slot.appendChild(makeButton("프레임 분석", () => analyzeOne(h, {
          getContext,
          compare: () => compareRelated(h, getRelated),
          needKey: () => noKey,
        }), "이 기사 제목의 프레임을 분석해요"));
      }
    }
  }

  // 묶음 화면: 제목 옆 "프레임 비교"(주요 12곳) + 기사마다 "프레임 분석"
  function decorateClusterPage(cluster) {
    const titleEl = document.querySelector(HFNaver.SELECTORS.clusterTitle);
    const compare = () => compareCluster(cluster, location.href, (result) => addChips(parseHeadlines(), result));
    if (titleEl && !titleEl.dataset.hfDone) {
      titleEl.dataset.hfDone = "1";
      titleEl.parentElement.appendChild(makeButton("프레임 비교", compare, "이 사건을 다룬 주요 12곳 언론사의 제목 프레임을 비교해요"));
    }
    for (const li of document.querySelectorAll(HFNaver.SELECTORS.item)) {
      if (li.dataset.hfDone) continue;
      const h = HFNaver.parseItem(li);
      const slot = h && infoSlot(li);
      if (!h || !slot) continue;
      li.dataset.hfDone = "1";
      h.cluster = cluster;
      slot.appendChild(makeButton("프레임 분석", () => analyzeOne(h, { getContext: async () => plain(parseHeadlines()), compare }), "이 기사 제목의 프레임을 분석해요"));
    }
  }

  function addChips(hs, result) {
    for (const h of hs) {
      const l = result.labels[h.id];
      const titleLink = h.element.querySelector(HFNaver.SELECTORS.titleLink);
      if (!l || !l.main || !titleLink) continue;
      let chip = h.element.querySelector(".hf-chip");
      if (!chip) {
        chip = document.createElement("span");
        chip.className = "hf-chip";
        titleLink.after(chip);
      }
      chip.innerHTML = `${sw(l.main)}${esc(l.main)}${l.sub ? ` · ${sw(l.sub)}${esc(l.sub)}` : ""}`;
    }
  }

  function run() {
    try {
      injectStyle();
      const cluster = parseClusterPage();
      if (cluster) decorateClusterPage(cluster);
      else decorateSection();
      learnPressOnce();
    } catch (e) {
      console.warn(TAG, "화면 읽기 실패 (네이버 화면 구조가 바뀌었을 수 있음)", e);
    }
  }

  // 팀 언론사 분석 (평소 이 언론사가 평가를 더/덜 붙이는지). 화면 표시에만 쓴다
  let outletStats = null;
  ask({ type: "outletStats" }, (r) => { outletStats = r; HFPanel.setOutlets(r); }, () => {});

  refreshModels();
  run();
  // "더보기"·지연 로딩으로 기사가 추가되면 버튼을 다시 붙인다 (0.5초 묶어서)
  let timer = null;
  new MutationObserver(() => { clearTimeout(timer); timer = setTimeout(run, 500); })
    .observe(document.body, { childList: true, subtree: true });
})();
