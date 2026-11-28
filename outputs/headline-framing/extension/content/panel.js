// 사건 비교 패널. 네이버 화면 CSS와 섞이지 않도록 Shadow DOM 안에 그린다.
// 프레임 색은 팀 대시보드(scripts/dashboard_template.html)의 --f0~--f6과 같다.

(function () {
  const FRAMES = ["사실 전달", "갈등", "원인·책임", "부정 결과·우려", "긍정 성과", "대응·조치", "기타"];
  const NONE = "분석 안 됨";

  const CSS = `
  :host { all: initial; }
  .wrap { --bg:#ffffff; --bg2:#f7f7f5; --fg:#1d1f22; --muted:#686b70; --line:#e2e2dd; --accent:#2f6fc9; --bad:#c93a37; --mark:#fff1b8;
    --f0:#9a9ca1; --f1:#d9701f; --f2:#2f6fc9; --f3:#c93a37; --f4:#2a9d8f; --f5:#7e4fc0; --f6:#c4c5c8; --fx:#e9e9e6;
    position:fixed; top:0; right:0; bottom:0; width:min(460px, 100vw); z-index:2147483646; display:flex; flex-direction:column;
    background:var(--bg); color:var(--fg); border-left:1px solid var(--line); box-shadow:-6px 0 24px rgba(0,0,0,.12);
    font:13px/1.55 system-ui, "Malgun Gothic", "Apple SD Gothic Neo", sans-serif; }
  @media (prefers-color-scheme: dark) { .wrap { --bg:#202225; --bg2:#17181a; --fg:#ececea; --muted:#a2a4a8; --line:#34363a; --accent:#5089df; --bad:#d9534f; --mark:#5a4a12;
    --f0:#8d9095; --f1:#d0712a; --f2:#5089df; --f3:#d9534f; --f4:#279b8e; --f5:#9a74d6; --f6:#5d5f63; --fx:#2c2e31; } }
  header { padding:14px 16px 10px; border-bottom:1px solid var(--line); }
  .top { display:flex; align-items:flex-start; gap:8px; }
  h2 { font-size:15px; margin:0; flex:1; line-height:1.4; }
  .meta { color:var(--muted); font-size:12px; margin-top:2px; }
  button { font:inherit; color:var(--fg); background:var(--bg); border:1px solid var(--line); border-radius:6px; padding:3px 9px; cursor:pointer; }
  button:hover { border-color:var(--muted); }
  .x { border:none; font-size:18px; line-height:1; padding:2px 6px; }
  .body { overflow-y:auto; overflow-x:hidden; padding:12px 16px 24px; flex:1; overflow-wrap:anywhere; }
  .left { color:var(--muted); font-size:11px; margin-top:1px; }
  .alert { border:1px solid var(--bad); color:var(--fg); border-radius:6px; padding:7px 10px; margin-bottom:12px; font-size:12px; }
  .facts { background:var(--bg2); border-radius:6px; padding:8px 10px; margin-bottom:14px; }
  .facts b { font-size:12px; color:var(--muted); font-weight:600; display:block; }
  .tag { display:inline-block; font-size:11px; border:1px solid var(--line); border-radius:4px; padding:0 5px; margin-left:4px; color:var(--muted); }
  .dist { margin-bottom:6px; }
  .dist .lbl { display:flex; justify-content:space-between; font-size:12px; color:var(--muted); margin:8px 0 3px; }
  .bar { display:flex; gap:2px; height:14px; }
  .seg { height:100%; min-width:3px; cursor:pointer; }
  .seg:hover, .seg:focus-visible { filter:brightness(1.12); outline:none; box-shadow:0 0 0 2px var(--bg), 0 0 0 3px var(--fg); }
  .legend .go { cursor:pointer; border-radius:4px; padding:1px 4px; margin:-1px -4px; }
  .legend .go:hover, .legend .go:focus-visible { background:var(--bg2); outline:none; }
  h3.flash { animation:hf-flash 1.2s ease; border-radius:4px; }
  @keyframes hf-flash { 0%, 40% { background:var(--mark); } 100% { background:transparent; } }
  .seg:first-child { border-radius:4px 0 0 4px; } .seg:last-child { border-radius:0 4px 4px 0; } .seg:only-child { border-radius:4px; }
  .legend { display:flex; flex-wrap:wrap; gap:4px 12px; margin:10px 0 14px; font-size:12px; }
  .legend span { display:inline-flex; align-items:center; gap:5px; }
  .sw { width:10px; height:10px; border-radius:2px; display:inline-block; flex:none; }
  .controls { display:flex; gap:6px; align-items:center; margin-bottom:8px; }
  .controls .on { background:var(--fg); color:var(--bg); border-color:var(--fg); }
  .controls .sp { flex:1; }
  .model { font:inherit; font-size:12px; padding:5px 6px; border:1px solid var(--line); border-radius:6px; background:var(--bg); color:var(--fg); max-width:190px; cursor:pointer; }
  h3 { font-size:13px; margin:16px 0 6px; display:flex; align-items:center; gap:6px; }
  h3 .n { color:var(--muted); font-weight:400; }
  ul { list-style:none; margin:0; padding:0; }
  li { padding:6px 0; border-top:1px solid var(--line); }
  li .press { font-size:12px; color:var(--muted); }
  li .press .star { color:var(--fg); font-weight:700; }
  li a { color:var(--fg); text-decoration:none; } li a:hover { text-decoration:underline; }
  mark { background:var(--mark); color:inherit; border-radius:2px; padding:0 1px; }
  .chip { display:inline-flex; align-items:center; gap:4px; font-size:11px; color:var(--muted); margin-left:6px; white-space:nowrap; }
  .warn { color:var(--bad); font-size:11px; }
  .note { color:var(--muted); font-size:11px; margin-top:18px; }
  .center { padding:40px 0; text-align:center; color:var(--muted); }
  /* 로딩 스켈레톤: 결과 화면과 같은 자리에 회색 블록을 깔아 둔다 */
  .loading { display:flex; align-items:center; gap:8px; color:var(--muted); font-size:12px; margin-bottom:12px; }
  .spin { width:12px; height:12px; border-radius:50%; border:2px solid var(--line); border-top-color:var(--accent); animation:hf-spin .8s linear infinite; flex:none; }
  .sk { --sk1:#ececea; --sk2:#f6f6f4; background:linear-gradient(90deg, var(--sk1) 25%, var(--sk2) 37%, var(--sk1) 63%); background-size:400% 100%;
    animation:hf-shimmer 1.4s ease infinite; border-radius:4px; }
  @media (prefers-color-scheme: dark) { .sk { --sk1:#2c2e31; --sk2:#36383c; } }
  .sk.line { height:11px; margin:6px 0; } .sk.bar { height:14px; } .sk.chip { height:10px; width:64px; display:inline-block; }
  .sk.btn { height:26px; width:56px; display:inline-block; border-radius:6px; }
  .skfacts { background:var(--bg2); border-radius:6px; padding:10px; margin-bottom:14px; }
  .skrow { padding:8px 0; border-top:1px solid var(--line); }
  @keyframes hf-shimmer { 0% { background-position:100% 50%; } 100% { background-position:0 50%; } }
  @keyframes hf-spin { to { transform:rotate(360deg); } }
  @media (prefers-reduced-motion: reduce) { .sk, .spin { animation:none; } }
  .err { color:var(--bad); white-space:pre-wrap; }
  .tip { position:fixed; pointer-events:none; background:var(--fg); color:var(--bg); font-size:12px; padding:4px 8px; border-radius:4px; display:none; z-index:2; }
  `;

  let host = null, root = null, state = null;

  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  // "분석 안 됨"은 프레임이 아니라서 색 대신 빗금으로 표시한다
  const color = (f) => (f === NONE ? "repeating-linear-gradient(135deg, var(--muted) 0 1.5px, transparent 1.5px 4px)" : `var(--f${FRAMES.indexOf(f)})`);

  // 제목에서 근거 표현을 <mark>로 표시 (근거는 제목 글자 그대로라는 규칙을 이용)
  function highlight(title, evidences) {
    const pieces = evidences.flatMap((e) => (e || "").split(" / ")).map((x) => x.trim()).filter((x) => x && title.includes(x));
    if (!pieces.length) return esc(title);
    const marks = new Array(title.length).fill(false);
    for (const p of pieces) { let i = title.indexOf(p); while (i >= 0) { for (let k = i; k < i + p.length; k++) marks[k] = true; i = title.indexOf(p, i + 1); } }
    let out = "", open = false;
    for (let i = 0; i < title.length; i++) {
      if (marks[i] && !open) { out += "<mark>"; open = true; }
      if (!marks[i] && open) { out += "</mark>"; open = false; }
      out += esc(title[i]);
    }
    return out + (open ? "</mark>" : "");
  }

  function ensureHost() {
    if (host && document.body.contains(host)) return;
    host = document.createElement("div");
    host.id = "hf-panel-host";
    root = host.attachShadow({ mode: "open" });
    document.body.appendChild(host);
  }

  function shell(inner) {
    const c = state.cluster;
    // 네이버가 이름을 안 붙인 묶음은 "관련 뉴스"로 나와서, 분석 뒤에는 기본 사실을 제목으로 쓴다
    const generic = !c.title || c.title === "관련 뉴스";
    const heading = generic && state.result && state.result.basefacts ? state.result.basefacts : (c.title || "사건 묶음");
    const pilot = state.headlines.filter((h) => h.pilotPress).length;
    const meta = state.scope === "pilot"
      ? `★ 주요 12곳 ${state.headlines.length}건 분석 · 묶음 전체 ${state.total}건`
      : state.headlines.length ? `전체 ${state.headlines.length}건 분석 · ★ 주요 12곳 ${pilot}건` : "";
    root.innerHTML = `<style>${CSS}</style><div class="wrap" role="dialog" aria-label="사건 프레임 비교">
      <header><div class="top"><h2>${esc(heading)}</h2><button class="x" data-act="close" aria-label="닫기">×</button></div>
      <div class="meta">${state.total ? meta : ""}</div></header>
      <div class="body">${inner}</div><div class="tip"></div></div>`;
    root.querySelector("[data-act=close]").onclick = close;
  }

  function counts(rows, labels) {
    const m = new Map([...FRAMES, NONE].map((f) => [f, 0]));
    for (const h of rows) { const l = labels[h.id]; m.set(l && l.main ? l.main : NONE, m.get(l && l.main ? l.main : NONE) + 1); }
    return m;
  }

  function barHtml(label, rows, labels) {
    const m = counts(rows, labels);
    const total = rows.length || 1;
    const segs = [...m.entries()].filter(([, n]) => n > 0)
      .map(([f, n]) => `<div class="seg" role="button" tabindex="0" data-go="${esc(f)}" style="flex:${n};background:${color(f)}" data-tip="${esc(`${f} ${n}건 (${Math.round((n / total) * 100)}%) · 눌러서 목록 보기`)}" aria-label="${esc(`${f} ${n}건, 목록으로 이동`)}"></div>`).join("");
    return `<div class="lbl"><span>${esc(label)}</span><span>${rows.length}건</span></div><div class="bar" role="img" aria-label="${esc(label + " 프레임 분포: " + [...m.entries()].filter(([, n]) => n).map(([f, n]) => f + " " + n).join(", "))}">${segs}</div>`;
  }

  function render() {
    const { headlines, result, scope, total } = state;
    const filter = scope === "pilot" ? "all" : state.filter;
    const labels = result.labels;
    const pilotRows = headlines.filter((h) => h.pilotPress);
    const all = counts(headlines, labels);
    const legend = [...FRAMES, NONE].filter((f) => all.get(f) > 0)
      .map((f) => `<span class="go" role="button" tabindex="0" data-go="${esc(f)}" title="${esc(f)} 목록으로 이동"><i class="sw" style="background:${color(f)}"></i>${esc(f)} ${all.get(f)}</span>`).join("");

    const rows = filter === "pilot" ? pilotRows : headlines;
    const groups = [...FRAMES, NONE].map((f) => [f, rows.filter((h) => ((labels[h.id] && labels[h.id].main) || NONE) === f)]).filter(([, r]) => r.length);
    const list = groups.map(([f, r]) => `<h3 data-frame="${esc(f)}" tabindex="-1"><i class="sw" style="background:${color(f)}"></i>${esc(f)} <span class="n">${r.length}건</span></h3><ul>${
      r.map((h) => {
        const l = labels[h.id] || {};
        const sub = l.sub ? `<span class="chip"><i class="sw" style="background:${color(l.sub)}"></i>서브 ${esc(l.sub)}</span>` : "";
        const warn = l.warnings && l.warnings.length ? `<div class="warn">⚠ ${esc(l.warnings.join(", "))}</div>` : "";
        return `<li><div class="press">${h.pilotPress ? '<span class="star">★</span> ' : ""}${esc(h.press)}${sub}</div>
          <a href="${esc(h.url)}" target="_blank" rel="noopener">${highlight(h.title, [l.mainEvidence, l.subEvidence])}</a>
          ${l.leftover ? `<div class="left">남는 표현: ${esc(l.leftover)}</div>` : ""}${warn}</li>`;
      }).join("")}</ul>`).join("");

    const notes = [
      `${esc(result.model)} 판단 · 코드북 ${esc(result.codebookVersion)}${result.exampleCount ? ` · 팀 라벨 예시 ${result.exampleCount}건 참고` : ""} · ${result.cached ? "저장된 결과" : "방금 분석"}`,
      "참고용 자동 분류입니다. 사람 라벨과 일치도는 아직 검증 전이에요.",
      state.cluster && state.cluster.source === "search" ? "이 기사는 네이버 사건 묶음이 없어서, 확장이 네이버 검색으로 같은 사건 기사를 찾았어요 (제목 유사도). 다른 사건이 섞이거나 빠질 수 있어요." : "",
      state.cluster && state.cluster.search ? `검색어 “${esc(state.cluster.search.query)}” · 검색 ${state.cluster.search.searched}건 → 최근 3일 ${state.cluster.search.recent}건 → 같은 사건 ${state.cluster.search.found}건` : "",
      result.truncated ? `기사가 많아 ${result.truncated}건은 분석하지 않았어요.` : "",
      result.problems && result.problems.length ? `확인 필요: ${esc(result.problems.join(", "))}` : "",
    ].filter(Boolean).map((t) => `<div>${t}</div>`).join("");

    const fact = all.get("사실 전달"), analyzed = headlines.length - all.get(NONE);
    const alert = analyzed >= 10 && fact / analyzed >= 0.9
      ? `<div class="alert">⚠ ${analyzed}건 중 ${fact}건이 사실 전달이에요. 모델이 판단을 건너뛰었을 수 있어요. 아래 모델 선택에서 더 큰 모델로 바꿔 보세요.</div>` : "";
    shell(`${alert}<div class="facts"><b>기본 사실 (LLM 추정)</b>${esc(result.basefacts || "-")}${result.policyEvent ? '<span class="tag">대책 발표 사건</span>' : ""}</div>
      <div class="dist">${scope === "pilot" ? barHtml("★ 주요 12곳", headlines, labels) : barHtml("전체 언론사", headlines, labels) + (pilotRows.length ? barHtml("★ 주요 12곳", pilotRows, labels) : "")}</div>
      <div class="legend">${legend}</div>
      <div class="controls">${scope === "pilot"
        ? (total > headlines.length ? `<button data-act="scope-all" title="다른 언론사까지 분석해서 시간이 더 걸려요">전체 ${total}건 분석</button>` : "")
        : `<button data-f="all" class="${filter === "all" ? "on" : ""}">전체</button><button data-f="pilot" class="${filter === "pilot" ? "on" : ""}">★ 12곳만</button>`}<span class="sp"></span>${modelSelect(result.model)}<button data-act="redo">다시 분석</button></div>
      ${list || '<div class="center">해당하는 기사가 없어요.</div>'}
      <div class="note">${notes}</div>`);

    root.querySelectorAll("[data-f]").forEach((b) => (b.onclick = () => { state.filter = b.dataset.f; render(); }));
    root.querySelector("[data-act=redo]").onclick = () => state.onRedo && state.onRedo();
    bindModel();
    const sa = root.querySelector("[data-act=scope-all]"); if (sa) sa.onclick = () => state.onScope && state.onScope("all");
    bindJumps();
    bindTips();
  }

  // 막대 조각·범례를 누르면 그 프레임 목록으로 스크롤
  function bindJumps() {
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const go = (f) => {
      let h = [...root.querySelectorAll("h3[data-frame]")].find((x) => x.dataset.frame === f);
      if (!h && state.filter === "pilot") { state.filter = "all"; render(); return go(f); } // 12곳만 보기에서 숨겨진 경우
      if (!h) return;
      h.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
      h.focus({ preventScroll: true });
      h.classList.remove("flash"); void h.offsetWidth; h.classList.add("flash");
    };
    root.querySelectorAll("[data-go]").forEach((el) => {
      el.onclick = () => go(el.dataset.go);
      el.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(el.dataset.go); } };
    });
  }

  function bindTips() {
    const tip = root.querySelector(".tip");
    root.querySelectorAll("[data-tip]").forEach((el) => {
      el.onmousemove = (e) => { tip.textContent = el.dataset.tip; tip.style.display = "block"; tip.style.left = `${Math.min(e.clientX + 12, innerWidth - 180)}px`; tip.style.top = `${e.clientY + 14}px`; };
      el.onmouseleave = () => { tip.style.display = "none"; };
    });
  }

  let loadingTimer = null;
  const stopLoading = () => { clearInterval(loadingTimer); loadingTimer = null; };

  function skeleton() {
    const w = [92, 78, 86, 70, 95, 82, 74];
    const rows = w.map((x, i) => `<div class="skrow"><div class="sk line" style="width:${i % 3 === 0 ? 70 : 54}px"></div><div class="sk line" style="width:${x}%"></div></div>`).join("");
    return `<div class="skfacts"><div class="sk line" style="width:96px"></div><div class="sk line" style="width:88%"></div><div class="sk line" style="width:56%"></div></div>
      <div class="sk line" style="width:72px;margin-top:10px"></div><div class="sk bar"></div>
      <div class="sk line" style="width:72px;margin-top:12px"></div><div class="sk bar"></div>
      <div style="display:flex;gap:12px;margin:14px 0">${'<span class="sk chip"></span>'.repeat(4)}</div>
      <div style="display:flex;gap:6px;margin-bottom:10px"><span class="sk btn"></span><span class="sk btn" style="width:72px"></span></div>
      <div class="sk line" style="width:90px;margin:16px 0 8px"></div>${rows}`;
  }

  function open(cluster, headlines, onRedo, opts = {}) {
    ensureHost();
    stopLoading();
    state = { cluster, headlines, result: null, filter: "all", onRedo, scope: opts.scope || "all", total: opts.total || 0, onScope: opts.onScope,
      models: opts.models || [], model: opts.model || "", onModel: opts.onModel };
    const step = headlines.length ? `프레임을 분석하는 중… 기사 ${headlines.length}건` : "같은 사건 기사를 불러오는 중…";
    const hint = headlines.length ? " · 보통 10~30초" : "";
    shell(`<div class="loading" role="status" aria-live="polite"><span class="spin"></span><span class="msg">${step}${hint}</span></div><div aria-hidden="true">${skeleton()}</div>`);
    const started = Date.now();
    const msgEl = root.querySelector(".loading .msg");
    loadingTimer = setInterval(() => {
      if (!msgEl.isConnected) return stopLoading();
      msgEl.textContent = `${step} · ${Math.round((Date.now() - started) / 1000)}초`;
    }, 1000);
  }

  // 모델 선택: 고르면 그 모델로 바로 다시 분석 (설정은 바꾸지 않음, 모델마다 결과는 따로 저장)
  function modelSelect(current) {
    if (!state.onModel) return "";
    const names = [...new Set([current, ...state.models].filter(Boolean))];
    if (names.length < 2) return "";
    return `<select class="model" data-act="model" title="고르면 이 모델로 다시 분석해요 (설정은 그대로)" aria-label="분석 모델">${names
      .map((n) => `<option value="${esc(n)}"${n === current ? " selected" : ""}>${esc(n)}</option>`).join("")}</select>`;
  }
  function bindModel() {
    const sel = root.querySelector("[data-act=model]");
    if (sel) sel.onchange = () => state.onModel && state.onModel(sel.value);
  }

  function showResult(result) { if (!state) return; stopLoading(); state.result = result; render(); }

  function showError(msg, withSettings) {
    if (!state) return;
    stopLoading();
    shell(`<div class="center"><div class="err">${esc(msg)}</div><div style="margin-top:12px;display:flex;gap:6px;justify-content:center">
      ${withSettings ? '<button data-act="opts">설정 열기</button>' : ""}${modelSelect(state.model)}<button data-act="redo">다시 시도</button></div></div>`);
    const o = root.querySelector("[data-act=opts]"); if (o) o.onclick = () => chrome.runtime.sendMessage({ type: "openOptions" });
    root.querySelector("[data-act=redo]").onclick = () => state.onRedo && state.onRedo();
    bindModel();
  }

  // 묶음에 주요 12곳 기사가 하나도 없을 때
  function showEmpty() {
    if (!state) return;
    stopLoading();
    shell(`<div class="center">이 묶음에는 주요 12곳 언론사 기사가 없어요.<div style="margin-top:12px">
      <button data-act="scope-all">전체 ${state.total}건 분석</button></div></div>`);
    root.querySelector("[data-act=scope-all]").onclick = () => state.onScope && state.onScope("all");
  }

  function close() { stopLoading(); if (host) host.remove(); host = null; state = null; }

  window.HFPanel = { FRAMES, open, showResult, showError, showEmpty, close, color };
})();
