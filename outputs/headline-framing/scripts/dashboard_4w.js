const D = JSON.parse(document.getElementById('data').textContent);
const FR = ['사실 전달', '갈등', '원인·책임', '부정 결과·우려', '긍정 성과', '대응·조치', '기타'];
const TYPES = ['종합일간지', '경제지', '방송'];
const VF = '검증 중';
const fi = (f) => Math.max(0, FR.indexOf(f));
const WK = Object.fromEntries(D.weeks.map((w) => [w.id, w]));
let week = (D.weeks.find((w) => w.available) || D.weeks[0]).id;
let focus = null;
let openKey = null;
const $ = (id) => document.getElementById(id);
const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
const labeled = (rows) => rows.filter((r) => r.main !== VF);
const count = (rows) => { const c = FR.map(() => 0); labeled(rows).forEach((r) => c[fi(r.main)]++); return c; };
const inWeek = (r) => week === 'all' || r.w === week;

// tooltip
const tip = $('tip');
function bindTip(node, text) {
  node.addEventListener('mousemove', (e) => { tip.textContent = text; tip.style.opacity = 1; tip.style.left = Math.min(e.clientX + 12, innerWidth - tip.offsetWidth - 8) + 'px'; tip.style.top = (e.clientY + 14) + 'px'; });
  node.addEventListener('mouseleave', () => { tip.style.opacity = 0; });
}
function bar(target, c, label) {
  target.replaceChildren();
  const n = c.reduce((a, b) => a + b, 0);
  target.setAttribute('role', 'img');
  target.setAttribute('aria-label', `${label}: ` + FR.map((f, i) => c[i] ? `${f} ${c[i]}건` : '').filter(Boolean).join(', '));
  c.forEach((v, i) => {
    if (!v) return;
    const s = el('div', 'seg' + (focus === i ? ' on' : ''));
    s.dataset.f = i; s.style.flex = v; s.style.background = `var(--f${i})`;
    bindTip(s, `${label} · ${FR[i]} ${v}건 (${Math.round(v / n * 100)}%)`);
    target.append(s);
  });
}
function dl(target, c) {
  target.replaceChildren();
  const n = c.reduce((a, b) => a + b, 0);
  c.forEach((v, i) => { if (!v) return; const s = el('span'); s.innerHTML = `${FR[i]} <b>${v}</b> (${Math.round(v / n * 100)}%)`; target.append(s); });
}
function chip(f, sub) {
  if (f === VF) { const c = el('span', 'chip vf', VF); c.title = '팀원 검증 30건 중 하나라 라벨을 가렸어요'; return c; }
  const i = fi(f);
  const c = el('span', `chip f${i}` + (sub ? ' sub' : '') + (focus === i ? ' on' : ''), sub ? `서브 ${f}` : f);
  c.dataset.f = i; if (!sub) c.style.background = `var(--f${i})`; return c;
}

// 지금까지 한 일
D.steps.forEach(([b, s, done]) => { const li = el('li', done ? 'done' : 'next'); li.append(el('b', null, b), el('span', 'muted', s)); $('steps').append(li); });
D.todo.forEach((t) => $('todo').append(el('li', null, t)));
$('method').innerHTML = D.method;

// legend
FR.forEach((f, i) => {
  const li = el('li'); const b = el('button', 'lg'); b.type = 'button'; b.setAttribute('aria-pressed', 'false');
  const sw = el('span', 'sw'); sw.style.background = `var(--f${i})`; b.append(sw, document.createTextNode(f));
  b.addEventListener('click', () => { focus = focus === i ? null : i; applyFocus(); });
  li.append(b); $('legend').append(li);
});
function applyFocus() {
  document.body.classList.toggle('focus', focus !== null);
  document.querySelectorAll('.lg').forEach((b, i) => b.setAttribute('aria-pressed', String(focus === i)));
  document.querySelectorAll('[data-f]').forEach((n) => n.classList.toggle('on', Number(n.dataset.f) === focus));
}

// 주 선택
const wbtn = D.weeks.map((w) => [w.id, `${w.label} · ${w.range}`]).concat([['all', '전체']]);
wbtn.forEach(([id, label]) => {
  const b = el('button', null, label); b.type = 'button'; b.dataset.w = id;
  b.setAttribute('aria-pressed', String(id === week));
  if (id !== 'all' && !WK[id].available) { b.disabled = true; b.title = '아직 데이터가 없어요'; b.style.opacity = .4; b.style.cursor = 'not-allowed'; }
  b.addEventListener('click', () => {
    week = id;
    $('weeks').querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
    if (openKey && !EVENTS.find((e) => e.key === openKey && inWeek(e))) closeEvent(false);
    render();
  });
  $('weeks').append(b);
});

const EVENTS = D.events.map((e) => {
  const rows = D.headlines.filter((r) => r.ev === e.key);
  return { ...e, rows, outlets: new Set(rows.map((r) => r.outlet)).size };
}).sort((a, b) => b.outlets - a.outlets || b.rows.length - a.rows.length);

function render() {
  const H = D.headlines.filter(inWeek);
  const evs = EVENTS.filter(inWeek);
  const wk = week === 'all' ? D.weeks.filter((w) => w.available) : [WK[week]];
  const curName = week === 'all' ? '전체' : `${WK[week].label} · ${WK[week].range}`;
  document.querySelectorAll('.cur-name').forEach((n) => { n.textContent = curName; });
  const vf = H.length - labeled(H).length;
  $('meta').textContent = `빅카인즈 ${wk.map((w) => w.range).join(', ')} · 언론사 ${new Set(H.map((r) => r.outlet)).size}곳 · 사건 ${evs.length}개 · 헤드라인 ${H.length.toLocaleString()}건 · 프레임: Claude silver (코드북 v4)`;
  $('k-col').textContent = wk.reduce((a, w) => a + w.collected, 0).toLocaleString();
  $('k-out').textContent = new Set(H.map((r) => r.outlet)).size;
  $('k-ev').textContent = evs.length;
  $('k-hl').textContent = H.length.toLocaleString();
  const miss = D.weeks.filter((w) => !w.available).map((w) => `${w.label}(${w.range})`);
  $('k-note').textContent = (miss.length ? `${miss.join(', ')}는 엑셀을 아직 못 받아서 비어 있어요. ` : '') + (vf ? `"검증 중" ${vf}건은 라벨을 가려 뒀어요.` : '') + (D.changed ? ` 코드북 v3 때보다 메인 프레임이 바뀐 제목은 ${D.changed}건이에요.` : '');
  const all = count(H); $('all-h').textContent = `메인 프레임 ${labeled(H).length.toLocaleString()}건`; bar($('all-bar'), all, '전체'); dl($('all-dl'), all);
  $('type-rows').replaceChildren();
  TYPES.forEach((t) => {
    const rows = H.filter((r) => r.type === t);
    const row = el('div', 'row'); row.append(el('div', null, t));
    const b = el('div', 'bar'); bar(b, count(rows), t); row.append(b, el('div', 'n', `${labeled(rows).length}건`));
    $('type-rows').append(row);
  });
  const subN = labeled(H).filter((r) => r.sub).length;
  $('type-note').textContent = `서브 프레임이 붙은 제목은 ${subN}건(${(subN / Math.max(1, labeled(H).length) * 100).toFixed(1)}%)이에요. 코드북대로 두 프레임이 정말 대등할 때만 붙였어요.`;
  $('events').replaceChildren();
  if (week === 'all') {
    $('ev-note').textContent = '주를 누르면 그 주의 사건 목록이 열려요.';
    D.weeks.forEach((w) => {
      const wr = D.headlines.filter((r) => r.w === w.id);
      const b = el('button', 'ev wsum'); b.type = 'button';
      const t = el('div', 't'); t.append(el('div', null, `${w.label} · ${w.range}`), el('span', null, w.available ? `사건 ${EVENTS.filter((e) => e.w === w.id).length}개 · ${wr.length}건` : '데이터 없음'));
      b.append(t);
      if (w.available) {
        const c = count(wr); const top = c.indexOf(Math.max(...c));
        const bb = el('div', 'bar'); bar(bb, c, w.label);
        b.append(el('div', 'k', EVENTS.filter((e) => e.w === w.id).slice(0, 4).map((e) => e.name).join(' · ') + ' …'), bb, el('div', 'top', `가장 많은 프레임: ${FR[top]} ${c[top]}건`));
        b.addEventListener('click', () => $('weeks').querySelector(`button[data-w="${w.id}"]`).click());
      } else { b.disabled = true; b.style.opacity = .5; b.style.cursor = 'default'; }
      $('events').append(b);
    });
  } else {
    $('ev-note').textContent = `${WK[week].label}(${WK[week].range}) 사건 ${evs.length}개예요. 다룬 언론사가 많은 순서고, 막대는 그 사건 제목들의 메인 프레임 비율이에요.`;
    evs.forEach((ev) => {
      const c = count(ev.rows); const top = c.indexOf(Math.max(...c));
      const b = el('button', 'ev'); b.type = 'button';
      const t = el('div', 't'); t.append(el('div', null, ev.name), el('span', null, `${ev.outlets}곳 · ${ev.rows.length}건`));
      const bb = el('div', 'bar'); bar(bb, c, ev.name);
      b.append(t, el('div', 'k', ev.kw), bb, el('div', 'top', `가장 많은 프레임: ${FR[top]} ${c[top]}건`));
      b.addEventListener('click', () => openEvent(ev));
      $('events').append(b);
    });
  }
  renderAmb();
  if (openKey) openEvent(EVENTS.find((e) => e.key === openKey), false);
  applyFocus();
}

function renderAmb() {
  const t = $('amb'); t.replaceChildren();
  const rows = D.amb.filter(inWeek);
  const hr = el('tr'); ['주', '사건', '제목', '이렇게 둠', '애매한 점'].forEach((h) => hr.append(el('th', null, h))); t.append(hr);
  if (!rows.length) { const tr = el('tr'); const td = el('td', 'empty', '이 주에는 따로 모은 사례가 없어요.'); td.colSpan = 5; tr.append(td); t.append(tr); return; }
  rows.forEach((r) => {
    const tr = el('tr');
    const lab = el('td'); lab.append(chip(r.main)); if (r.sub) lab.append(chip(r.sub, true));
    tr.append(el('td', null, WK[r.w].label), el('td', null, r.evname), el('td', null, r.headline), lab, el('td', null, r.memo));
    t.append(tr);
  });
}

function openEvent(ev, scroll = true) {
  openKey = ev.key;
  $('events-sec').hidden = true; $('detail').hidden = false;
  $('d-title').textContent = `${ev.name}`;
  const ds = ev.rows.map((r) => r.date).sort();
  $('d-meta').textContent = `${WK[ev.w].label} · ${ds[0]} – ${ds[ds.length - 1]} · 언론사 ${ev.outlets}곳 · 제목 ${ev.rows.length}건 · 키워드: ${ev.kw}`;
  $('d-bf').replaceChildren(el('b', null, '기본 사실'), document.createTextNode(ev.basefact));
  const c = count(ev.rows); bar($('d-bar'), c, ev.name); dl($('d-dl'), c);
  const g = $('d-groups'); g.replaceChildren();
  TYPES.forEach((t) => {
    const box = el('div'); box.append(el('h3', null, t));
    const wrap = el('div', 'outlets');
    const byO = {};
    ev.rows.filter((r) => r.type === t).forEach((r) => (byO[r.outlet] ||= []).push(r));
    const names = D.outlets.filter((o) => byO[o]);
    if (!names.length) wrap.append(el('p', 'empty', '이 유형 언론사는 이 사건을 다루지 않았어요.'));
    names.forEach((o) => {
      const card = el('div', 'ol'); card.append(el('div', 'name', `${o} · ${byO[o].length}건`));
      const ul = el('ul');
      byO[o].sort((a, b) => a.date.localeCompare(b.date)).forEach((r) => {
        const li = el('li'); li.append(chip(r.main));
        if (r.sub) li.append(chip(r.sub, true));
        li.append(document.createTextNode(r.headline), el('span', 'd', r.date.slice(5)));
        li.title = (r.mev ? `근거: ${r.mev}` + (r.sev ? ` · 서브 근거: ${r.sev}` : '') + ' · ' : '') + `라벨 방식: ${r.how}`;
        ul.append(li);
      });
      card.append(ul); wrap.append(card);
    });
    const none = D.outlets.filter((o) => D.otype[o] === t && !byO[o]);
    if (names.length && none.length) wrap.append(el('p', 'empty', `안 다룬 곳: ${none.join(', ')}`));
    box.append(wrap); g.append(box);
  });
  applyFocus();
  if (scroll) { $('detail').scrollIntoView({ block: 'start' }); $('back').focus({ preventScroll: true }); }
}
function closeEvent(scroll = true) {
  openKey = null; $('detail').hidden = true; $('events-sec').hidden = false;
  if (scroll) $('events-sec').scrollIntoView({ block: 'start' });
}
$('back').addEventListener('click', () => closeEvent());

render();
