// 결과보고서(.docx) 만들기
//   cd outputs/headline-framing/report && npm install --no-save docx@9 && python make_figures.py && node build_report.js
// 확장 정확도 결과는 ../experiments/extension_eval/results/summary.json 에서 읽는다 (없으면 "시험 중"으로 표시).
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, ShadingType,
  AlignmentType, BorderStyle, LevelFormat, Footer, PageNumber, HeadingLevel, ExternalHyperlink,
} = require("docx");

const HERE = __dirname;
const FIG = path.join(HERE, "figures");
const SUMMARY = path.join(HERE, "../experiments/extension_eval/results/summary.json");
const ev = fs.existsSync(SUMMARY) ? JSON.parse(fs.readFileSync(SUMMARY, "utf8")) : null;

const FONT = "맑은 고딕";
const BODY = 20; // 10pt (half-points)
const PAGE_W = 11906, MARGIN = 1134; // A4, 2cm
const TEXT_W = PAGE_W - 2 * MARGIN;
const BLUE = "2F6DB5", GREY = "F3F4F6", INK = "1F2933", MUTED = "6B7280";

// **굵게** 표시를 TextRun으로
function runs(text, opts = {}) {
  return String(text).replace(/`/g, "").split(/(\*\*[^*]+\*\*)/).filter(Boolean).map((s) =>
    s.startsWith("**") ? new TextRun({ text: s.slice(2, -2), bold: true, font: FONT, size: opts.size || BODY, color: opts.color })
      : new TextRun({ text: s, font: FONT, size: opts.size || BODY, color: opts.color, italics: opts.italics }));
}
const P = (t, o = {}) => new Paragraph({ children: runs(t, o), spacing: { after: o.after ?? 100, line: 300 }, alignment: o.align });
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: t, font: FONT })] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: t, font: FONT })] });
const B = (t, level = 0) => new Paragraph({ numbering: { reference: "bul", level }, children: runs(t), spacing: { after: 50, line: 290 } });
const CAP = (t) => new Paragraph({ children: runs(t, { size: 17, color: MUTED }), alignment: AlignmentType.CENTER, spacing: { after: 160 } });

function figure(file, widthCm, caption) {
  const buf = fs.readFileSync(path.join(FIG, file));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  const px = Math.round(widthCm * 37.8);
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 80, after: 40 }, keepNext: true,
      children: [new ImageRun({ type: "png", data: buf, transformation: { width: px, height: Math.round(px * h / w) } })] }),
    CAP(caption),
  ];
}

const border = { style: BorderStyle.SINGLE, size: 4, color: "D1D5DB" };
const borders = { top: border, bottom: border, left: border, right: border };
function table(header, rows, widths, opts = {}) {
  const total = widths.reduce((a, b) => a + b, 0);
  const cell = (t, i, head) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA }, borders,
    shading: head ? { type: ShadingType.CLEAR, fill: "E8EEF7", color: "auto" } : undefined,
    margins: { top: 50, bottom: 50, left: 90, right: 90 },
    children: [new Paragraph({ alignment: (opts.center || []).includes(i) ? AlignmentType.CENTER : AlignmentType.LEFT,
      children: runs(head ? `**${t}**` : t, { size: opts.size || 17 }), spacing: { line: 260 } })],
  });
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ tableHeader: true, children: header.map((t, i) => cell(t, i, true)) }),
      ...rows.map((r) => new TableRow({ children: r.map((t, i) => cell(t, i, false)) }))],
  });
}
const gap = (n = 80) => new Paragraph({ children: [], spacing: { after: n } });

// 회색 상자 (프롬프트, 요약)
function boxed(lines, mono = true) {
  return new Table({
    width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: [TEXT_W],
    rows: [new TableRow({ children: [new TableCell({
      width: { size: TEXT_W, type: WidthType.DXA }, borders,
      shading: { type: ShadingType.CLEAR, fill: GREY, color: "auto" },
      margins: { top: 100, bottom: 100, left: 150, right: 150 },
      children: lines.map((l) => mono
        ? new Paragraph({ spacing: { after: 0, line: 250 }, children: [new TextRun({ text: l || " ", font: "Consolas", size: 15, color: INK })] })
        : new Paragraph({ spacing: { after: 60, line: 290 }, children: runs(l, { size: 19 }) })),
    })] })],
  });
}

const fmt = (x, d = 0) => (x * 100).toFixed(d) + "%";
const k2 = (x) => x.toFixed(2);

// ───────── 본문 ─────────
const REPO = "https://github.com/qkrwoals0525-cmyk/JMHM";
const DASH = "https://claude.ai/artifact/CymgyktmyCkR6gjNMxipNQ";

const title = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 },
    children: [new TextRun({ text: "같은 사건, 다른 제목", font: FONT, size: 40, bold: true, color: INK })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 160 },
    children: [new TextRun({ text: "뉴스 헤드라인 프레임 분석과 네이버 뉴스 실시간 프레임 표시 도구", font: FONT, size: 24, color: MUTED })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 40 },
    children: runs("ENG3510 인공지능을 위한 데이터분석 · 기말 프로젝트 결과보고서 · 2026-12-08", { size: 18, color: MUTED }) }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 40 },
    children: runs("20260363 · 20260394", { size: 18 }) }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [
    new TextRun({ text: "GitHub ", font: FONT, size: 18, color: MUTED }),
    new ExternalHyperlink({ link: REPO, children: [new TextRun({ text: REPO, font: FONT, size: 18, style: "Hyperlink" })] }),
    new TextRun({ text: "   ·   대시보드 ", font: FONT, size: 18, color: MUTED }),
    new ExternalHyperlink({ link: DASH, children: [new TextRun({ text: "claude.ai/artifact/…", font: FONT, size: 18, style: "Hyperlink" })] }),
  ] }),
];

const evLine = ev
  ? `**확장:** 실시간 도구(Gemini 무료 티어)는 검증 30건에서 사람 둘과 ${fmt(ev.val_h[1])}·${fmt(ev.val_j[1])}(κ ${k2(ev.val_h[2])}·${k2(ev.val_j[2])}), 처음 보는 사건 제목 ${ev.held[0]}건에서 팀 라벨과 ${fmt(ev.held[1])}(κ ${k2(ev.held[2])}) 일치했다.`
  : "**확장:** 실시간 도구의 정확도 시험 결과는 5.4절.";

const summary = [
  boxed([
    "**문제:** 같은 사건이라도 제목이 무엇을 앞세우느냐(프레임)에 따라 독자가 사건을 다르게 받아들인다. 언론사마다 얼마나 다른지 수천 건 규모로 보려면 사람이 다 읽을 수 없다.",
    "**방법:** 빅카인즈 8주(2026-10-07~12-02) 12개 언론사의 같은 사건 233개, 제목 6,549건에 Claude가 코드북(프레임 7개)으로 라벨을 붙였다. 같은 규칙으로 네이버 뉴스 화면에서 프레임을 바로 보여 주는 크롬 확장을 만들었다.",
    "**결과:** 제목의 78%는 사실 전달이었다. 언론사 사이 차이는 작지만 있다(Cramér's V 0.060, 사건 안 순열 p 0.0005). KBS·동아일보·YTN은 평가를 덜, 한국일보·MBC·SBS는 더 붙였다. 코드북 버전이 바뀌어도 방향은 같았다.",
    "**검증:** 무작위 30건에서 사람–Claude 일치 κ 0.65·0.37로 사람끼리(κ 0.27)보다 높았다. 싼 모델(TF-IDF 등)은 κ 0.22~0.41로 Claude를 대신하지 못했다. " + evLine,
    "**개선:** 코드북을 v1→v5.1로 6번, 확장을 v0.1→v0.5로 고치며 각 변경을 다시 시험했다(6장).",
  ], false),
  gap(120),
];

const sec1 = [
  H1("1. 문제"),
  P("프레이밍은 현실의 어떤 면을 골라 두드러지게 해서 특정한 문제 정의·원인·평가를 부각하는 일이다(Entman, 1993). 포털에서 뉴스를 보는 독자는 대부분 제목만 읽기 때문에, 같은 사건이라도 제목의 프레임이 사건 인식을 좌우한다. 실제로 파일럿에서 같은 10월 소비자물가 2.8%를 한 언론사는 \"두 달 연속 둔화\"(긍정)로, 다른 언론사는 \"석유류 뜀박질\"(부정)로 전했다."),
  P("이 차이를 언론사 단위로 말하려면 같은 사건의 제목을 많이 모아 같은 기준으로 판단해야 한다. 사람이 수천 건을 일관되게 분류하기는 어렵고, 사람끼리도 판단이 갈린다(5.1절, κ 0.27). 그래서 다음 세 질문과 한 가지 도구 목표를 세웠다."),
  B("**Q1.** 같은 사건의 헤드라인에서 언론사별 프레임 선택은 얼마나 갈리는가?"),
  B("**Q2.** 프레임은 어떤 표현(평가어, 인용, 질문, 수치)으로 드러나는가?"),
  B("**Q3.** Claude가 붙인 프레임은 사람 판단과 얼마나 일치하는가?"),
  B("**도구.** 독자가 네이버 뉴스를 보는 그 자리에서, 같은 규칙으로 이 제목의 프레임과 다른 언론사 제목을 비교해 보여 줄 수 있는가?"),
  P("목표는 프레임 분포를 기술하는 것이고, 특정 언론사가 편향됐다고 판정하는 것이 아니다. 프레임은 누구 편인지를 담지 않는다.", { italics: true }),
];

const sec2 = [
  H1("2. 데이터와 전체 흐름"),
  ...figure("fig1_pipeline.png", 16.5, "그림 1. 전체 흐름. 위 줄은 분석 파이프라인, 아래 줄은 같은 코드북과 팀 라벨을 쓰는 크롬 확장이다."),
  B("**수집:** 빅카인즈에서 2026-10-07~12-02 8주(W1~W8), 정치·경제·사회. 언론사는 종합일간지 6(조선·중앙·동아·한국·경향·한겨레), 경제지 2(매일경제·한국경제), 방송 4(KBS·MBC·SBS·YTN). 1회 내려받기 한도(2만 건) 때문에 1주씩 받았다."),
  B("**사건 묶기:** 제목 글자 2~3개 묶음 TF-IDF 코사인 0.5 이상을 단일 연결로 묶고, 12곳 중 10곳 이상이 다룬 사건만 남겼다. 개인 피해자 범죄는 빼고, 주가처럼 날마다 바뀌는 지표는 날짜로 나눴다. 섞임이 의심되는 묶음에는 자동으로 ⚠ 표시를 붙였다(`make_week.py`). 결과: 사건 233개, 제목 6,549건."),
  B("**기본 사실:** 사건마다 모든 언론사가 공통으로 쓰는 사실(누가, 무엇을, 수치)을 한 문장으로 정했다. 프레임 판단의 기준점이다."),
  B("**코드북(v5.1):** 프레임 7개와 판단 절차. 핵심은 \"기본 사실을 지우고 남는 표현이 프레임\"이라는 규칙이다. 남는 표현이 대등하게 두 개면 서브 프레임을 하나 더 붙인다."),
  gap(40),
  table(["프레임", "정의", "단서 예"], [
    ["사실 전달", "기본 사실 말고 남는 표현이 없음", "의결, 상정, 추진, 강화안 발표"],
    ["갈등", "행위자 사이 대립·반발·맞대응", "강행, 반발, 맞불, 상대를 비판하는 인용"],
    ["원인·책임", "이유나 책임 주체를 밝힘", "~에, 직후, 틈타, 책임 규명"],
    ["부정 결과·우려", "손실·위험·대가·고통, 비꼼", "뜀박질, 비상, 후폭풍, 야반도주"],
    ["긍정 성과", "기록·회복·혜택, 제3자의 환영", "껑충, 회복, 대란 피했다"],
    ["대응·조치", "문제를 막거나 수습하려는 대책", "체불 막는다, 형사고발, 협의"],
    ["기타", "어느 쪽으로도 보기 어려움", "사설의 당부"],
  ], [1700, 4100, 3838]),
  CAP("표 1. 프레임 7개 (Semetko & Valkenburg, 2000; Entman, 1993을 바탕으로 팀이 정의). 전체 규칙은 저장소 docs/codebook.md."),
];

const sec3 = [
  H1("3. AI 활용"),
  P("AI는 세 곳에 썼다. (1) Claude가 코드북에 따라 6,549건에 라벨을 붙였고, (2) 두 팀원이 각자의 Claude와 일하면서 저장소의 공유 기록으로 결정을 맞췄고, (3) 크롬 확장에서 무료 LLM(Gemini)이 같은 코드북으로 실시간 판단을 한다."),
  H2("3.1 Claude 라벨링 스킬 (분석)"),
  P("라벨링 절차를 Claude Code 스킬(`skills/headline-frame-labeling/SKILL.md`)로 만들어 주마다 같은 순서로 돌렸다. 스킬은 코드북 전문과 보정용 예시, 다음 작업 순서를 담는다."),
  B("**① 기본 사실 정하기** → **② 걸러내기:** 남는 말이 2개 이하이거나, 팀 라벨로 학습한 TF-IDF 로지스틱 회귀가 사실 전달 확률 0.97 이상을 주는 제목은 사실 전달로 두고, 거의 같은 제목은 앞 라벨을 따른다. 걸러낸 것의 10%는 Claude가 다시 본다."),
  B("**③ 50건씩 분류:** 제목마다 메인·서브 프레임과 근거 표현을 제목에서 글자 그대로 옮긴다. 언론사 이름은 보지 않는다(추가 규칙 4). **④ 검사:** 근거가 제목에 없거나 프레임 이름이 틀리면 다시 본다."),
  B("결과: 6,549건 중 Claude가 직접 읽은 제목 4,982건(76%), 걸러냄 1,425건, 유사 제목 142건. 판단이 애매한 제목은 Claude가 모아 사람에게 묻고(애매 사례 118건), 그 답을 코드북 개정 제안(H-01~H-29)으로 정리했다."),
  H2("3.2 두 사람, 두 Claude의 협업 방식"),
  P("두 팀원이 각자의 Claude로 같은 저장소에서 일했기 때문에, 처음에는 두 Claude의 규칙 해석이 갈렸다(v1 대 v3 불일치 71건). 그래서 저장소에 `context/` 폴더를 두고 Claude가 작업을 시작할 때 STATUS(누가 무엇을 하는지)·DECISIONS(합의된 결정 D-001~D-014)·상대의 최근 로그를 읽고, 끝날 때 세션 로그를 남기게 했다(로그 39개). 라벨링 규칙은 코드북 한 곳에만 두고 개인 메모리에는 적지 않는다(D-003). 확장도 코드북과 팀 라벨을 스크립트로 복사해서만 쓴다(D-013)."),
  H2("3.3 크롬 확장: 네이버 뉴스에서 실시간 프레임 표시 (재민)"),
  P("분석 결과는 지난 기사에 대한 것이다. 독자가 오늘 기사를 볼 때 같은 규칙을 쓰도록 크롬 확장(Manifest V3)을 만들었다. 조건은 **비용 0원**이다."),
  B("**화면:** 네이버 뉴스의 기사마다 \"프레임 분석\" 버튼 → 제목 아래 상자에 메인·서브 프레임, 근거 표현, 남는 표현을 보여 준다. \"다른 언론사와 비교\"를 누르면 같은 사건 제목들을 한 번에 분석해 주요 12곳 분포 막대, 프레임별 제목 목록, 근거 강조 패널을 연다."),
  B("**LLM:** Gemini 무료 티어. 기사 하나는 가벼운 `gemini-3.5-flash-lite`, 여러 제목 비교는 `gemini-3.5-flash`. 패널에서 모델을 바꿔 다시 분석할 수 있고, 로컬 Ollama도 고를 수 있다. 키는 브라우저 안(chrome.storage)에만 저장한다."),
  B("**같은 사건 찾기:** 네이버가 묶어 준 사건(클러스터)은 \"기사 더보기\" 페이지까지 읽는다. 묶음이 없는 일반 기사는 제목 핵심어로 네이버 뉴스 검색(NAVER API HUB)을 하고, 분석 파이프라인과 같은 제목 TF-IDF 유사도로 최근 3일 같은 사건 기사만 고른다."),
  B("**프롬프트:** 시스템 메시지 = 코드북 전문. 사용자 메시지 = 기본 사실 쓰기 → 남는 표현(leftover) 적기 → 메인·서브·근거 정하기 → JSON. 여기에 분석할 제목과 글자가 비슷한 **팀 라벨 예시 최대 12건**을 넣는다(8주 라벨 6,308건 중 IDF 가중 글자 2-gram 유사도로 고름, 사건당 2건, 사실 전달 3건까지, 빠진 프레임 보충. 고르는 데 약 4~10ms)."),
  B("**응답 검사:** 프레임 이름 표기 차이를 고치고, 근거가 제목에 글자 그대로 없으면 ⚠ 표시. JSON이 깨지면 항목 이름을 기준으로 살려 읽고, 하나도 못 읽으면 한 번 다시 묻는다. 결과는 (모델, 코드북 버전, 기사 목록) 단위로 저장해 같은 기사를 다시 부르지 않는다."),
  B("**언론사 평소 경향(v0.5):** LLM에는 언론사 이름을 보내지 않는다. 라벨이 나온 뒤 화면에만 팀 8주 분석(4.3절)을 \"이 언론사 평소: 평가를 +7.6%p 더 붙이는 편(95% +2.2~+13.1)\"처럼 이번 사건 값과 나란히 보여 주고, \"정치 성향이 아님, 표본 크기\" 주의를 함께 띄운다."),
  H2("3.4 실제 프롬프트 (기사 하나 분석, 발췌)"),
  boxed([
    "[system] 너는 뉴스 헤드라인 프레임 라벨러다. 아래 코드북이 유일한 규칙이다. 코드북에 없는 규칙을 만들지 않는다.",
    "언론사 정보는 주어지지 않는다. 제목과 기본 사실만 보고 판단한다 (코드북 추가 규칙 4).",
    "===== 코드북 시작 ===== (docs/codebook.md v5.1 전문, 약 1만 1천 자) ===== 코드북 끝 =====",
    "",
    "[user] 라벨을 붙일 제목은 하나다. 아래 '같은 사건의 다른 제목' N건은 기본 사실을 정하는 데만 참고한다.",
    "팀 라벨 예시 12건 (판단 방식을 맞추는 참고용이고, 규칙은 코드북을 따른다):",
    "- 기본 사실: … | 제목: … → 메인: 갈등 (근거: 강행)",
    "할 일:",
    "1. 같은 사건 제목들이 공통으로 담은 기본 사실(누가, 무엇을, 수치)을 한 문장으로 쓴다. 평가하는 말은 넣지 않는다.",
    "2. (1) 기본 사실에 해당하는 말을 지우고, 남는 표현을 제목에서 글자 그대로 leftover에 적는다.",
    "   (2) leftover의 표현마다 어느 프레임인지 보고 메인 프레임, 메인 근거, (필요할 때만) 서브를 정한다.",
    "   (3) leftover가 비어 있지 않은데 사실 전달로 정했다면, 단서 표현과 예시로 한 번 더 확인한다.",
    "JSON 하나만 출력한다: {\"basefacts\":\"...\",\"labels\":[{\"id\":\"t\",\"leftover\":\"...\",\"main\":\"...\",",
    "                      \"main_evidence\":\"...\",\"sub\":\"\",\"sub_evidence\":\"\"}]}",
  ]),
  CAP("전체 코드는 extension/background/service-worker.js (buildSingleMessages, buildMessages)."),
];

const sec4 = [
  H1("4. 결과"),
  H2("4.1 전체와 언론사 유형별 (Q1)"),
  P("6,549건 중 사실 전달 77.9%, 갈등 8.3%, 부정 결과·우려 6.2%, 원인·책임 2.8%, 대응·조치 2.3%, 긍정 성과 2.1%, 기타 0.4%였다. 서브 프레임이 붙은 제목은 25건(0.4%)뿐이다. 같은 사건 안의 제목끼리는 독립이 아니어서, 사건 안에서만 언론사 라벨을 섞는 순열 검정(2,000번)으로 p값을 냈다."),
  table(["유형", "사실 전달", "갈등", "원인·책임", "부정", "긍정", "대응·조치", "평가 있음"], [
    ["종합일간지 (6곳)", "76.1%", "8.6%", "3.1%", "6.7%", "2.0%", "2.8%", "23.9%"],
    ["경제지 (2곳)", "78.7%", "6.9%", "3.3%", "6.2%", "2.7%", "1.8%", "21.3%"],
    ["방송 (4곳)", "79.6%", "8.5%", "2.2%", "5.7%", "2.0%", "2.0%", "20.4%"],
  ], [1900, 1100, 1000, 1100, 1000, 1000, 1200, 1338], { center: [1, 2, 3, 4, 5, 6, 7] }),
  CAP("표 2. 유형별 메인 프레임 (Cramér's V 0.053, 사건 안 순열 p 0.004). 기타 열 생략."),
  P("유형 사이 차이는 통계적으로는 있지만 **크기는 매우 작다**(V 0.053). 주 하나씩 보면 어느 주도 p < 0.05가 아니다."),
  H2("4.2 언론사 12곳별"),
  P("언론사마다 다룬 사건이 조금씩 달라서, \"같은 사건의 다른 언론사 평균보다 평가 프레임(사실 전달이 아닌 것)을 얼마나 더 붙였나\"를 %p로 내고 사건 단위 부트스트랩(1,000번)으로 95% 구간을 구했다(그림 2)."),
  ...figure("fig2_outlets.png", 14.5, "그림 2. 언론사별 평가 프레임 비율 차이. 색이 있는 곳은 95% 구간이 0을 넘지 않는 곳이다."),
  B("12곳 × 메인 프레임: **Cramér's V 0.060, 순열 p 0.0005.** 구간이 0을 넘지 않는 곳은 덜 붙임 KBS(−4.8)·동아일보(−3.1)·YTN(−2.5), 더 붙임 한국일보(+4.4)·MBC(+4.6)·SBS(+7.6)이다."),
  B("같은 방송 안에서도 KBS·YTN과 MBC·SBS가 반대쪽이라 유형으로 묶으면 차이가 상쇄된다. 4.1절에서 유형 차이가 작게 나온 이유다."),
  B("해석 주의: 이것은 **제목에 평가를 얼마나 덧붙이는가(제목 쓰는 방식)**의 차이다. 속보형 제목이 많은 곳은 사실 전달 비율이 높게 나온다. 정치적 스탠스로 읽으면 안 된다."),
  H2("4.3 프레임이 드러나는 표현 (Q2)"),
  P("평가 라벨의 약 24%(갈등·대응·조치는 약 35%)는 근거가 전부 따옴표 안, 즉 남의 말 인용이었다. 언론사는 직접 평가하기보다 \"누구의 어떤 말을 제목에 올릴지\"로 프레임을 만든다. 인용 근거를 빼고 계산해도 언론사 순서는 거의 같았다. 파일럿의 윤석열 선거법 2심 제목 42건 중 34건이 판결보다 \"국힘 397억 반환\"을 앞세운 것처럼, 같은 사실 중 무엇을 제목 앞에 두느냐도 프레임을 만든다."),
];

const evRows = ev ? ev.rows : null;
const sec5 = [
  H1("5. 검증"),
  H2("5.1 사람과 Claude의 일치 (Q3)"),
  P("8주 데이터와 별도로, 파일럿에서 무작위로 뽑은 30건(`data/headline-framing/pilot/verify_ids.csv`)을 두 팀원이 Claude 라벨을 보지 않고 각자 분류했다."),
  table(["비교", "메인 일치", "Cohen's κ"], [
    ["훈민 – 재민 (사람끼리)", "50%", "0.27"],
    ["훈민 – Claude (v5.1)", "77%", "0.65"],
    ["재민 – Claude (v5.1)", "57%", "0.37"],
  ], [4600, 2500, 2538], { center: [1, 2] }),
  CAP("표 3. 검증 30건 일치도. 셋의 Krippendorff α는 0.49(v4 기준)."),
  B("사람끼리보다 사람–Claude 일치가 높다. 프레임 판단은 원래 사람마다 갈리는 일이고, Claude는 코드북을 일관되게 적용한다는 뜻이다. 그래서 이 프로젝트의 라벨은 \"정답\"이 아니라 **한 규칙을 일관되게 적용한 silver 라벨**로 본다."),
  B("어긋난 예: \"가상자산 과세, 또다시 유예하나\" — 사람 둘 다 부정으로 봤지만 Claude(v5)는 \"또다시\" 하나만 남는 약한 단서로 보고 사실 전달로 붙였다. 반복 강조를 사람은 평가로 느낀다는 점을 한계로 적었다."),
  H2("5.2 더 싼 방법으로 Claude를 대신할 수 있는가"),
  table(["방법", "Claude 라벨 대비", "결론"], [
    ["전부 사실 전달로 (기준선)", "일치 71~74%, κ 0.00", "-"],
    ["TF-IDF + 로지스틱 회귀 (제목만)", "κ 0.22~0.27", "기준선보다도 못함"],
    ["같은 모델 + 기본 사실을 지운 남는 말", "κ 0.41", "기본 사실 지우기가 핵심임을 확인"],
    ["단서 사전 규칙 라벨러", "일치 82~85%, κ 약 0.6", "새 사건의 새 평가어를 놓침"],
  ], [3800, 2700, 3138]),
  CAP("표 4. 대안 비교 (주 단위·사건 단위로 떼어 시험). experiments/baseline7, frame_classifier, rule_labeler."),
  P("어떤 대안도 Claude 라벨을 대신할 수준이 아니었다. 학습 데이터를 두 배로 늘릴 때마다 κ가 약 0.03씩만 올라, 글자 조각 모델로는 \"기본 사실을 빼고 평가어가 남았나\"를 배우기 어렵다. 그래서 모델은 확실한 사실 전달만 걸러내는 데 쓰고(틀린 비율 0.6%), 판단은 LLM에 맡겼다. 크롬 확장도 같은 이유로 LLM을 쓴다."),
  H2("5.3 규칙을 바꿔도 결론이 유지되는가"),
  P("코드북이 바뀔 때마다 결론이 뒤집히면 결과를 믿을 수 없다. 4주(v4), 8주(v5), 8주(v5.1) 세 번 모두 \"덜 붙임 KBS·동아·YTN, 더 붙임 한국일보·MBC·SBS\" 방향이 같았다. 걸러낸 제목을 빼고 Claude가 직접 읽은 제목만 써도 유형별 결과가 같았고(V 0.058, p 0.008), 인용 근거를 빼도 언론사 순서는 거의 같았다."),
  H2("5.4 크롬 확장의 정확도와 속도"),
  P("확장의 판단 코드(`service-worker.js`)를 고치지 않고 Node에서 그대로 불러 실제 Gemini 무료 티어로 시험했다(`experiments/extension_eval/`). 실제 뉴스는 팀 예시에 없는 새 사건이므로, **시험 사건 26개의 제목은 팀 예시에서 모두 뺐다**(6,308건 중 804건). 시험 세트는 (a) 사람 라벨이 있는 검증 30건, (b) 떼어 둔 사건 10개에서 고른 제목 100건(기사 하나 분석), (c) 같은 10개 사건을 사건마다 한 번에 비교(338건)다. Gemini 무료 서버 과부하(503)·응답 지연으로 실패한 호출은 다시 시도했고, 끝내 실패한 제목 5건과 사건 3개는 빼고 계산했다."),
  ...(evRows ? [
    table(["시험", "모델", "n", "메인 일치", "κ", "사실 전달 여부 κ", "응답 시간(중앙값)"], evRows,
      [2300, 1500, 600, 1100, 800, 1500, 1838], { center: [2, 3, 4, 5, 6] }),
    CAP("표 5. 확장 정확도. 정답은 사람 라벨(검증 30건) 또는 팀 silver 라벨(떼어 둔 사건)."),
    ...(fs.existsSync(path.join(FIG, "fig3_extension.png")) ? figure("fig3_extension.png", 13, "그림 3. 확장(주황)과 참고 기준(회색)의 메인 프레임 일치율.") : []),
    ...ev.notes.map((n) => B(n)),
  ] : [P("(시험 결과를 넣는 중)")]),
];

const sec6 = [
  H1("6. 개선"),
  P("진행하며 발견한 문제와 고친 방법, 다시 시험한 결과다. 위 다섯 줄은 분석(코드북·라벨링), 아래 여섯 줄은 크롬 확장이다. 각 변경의 이유와 날짜는 `context/DECISIONS.md`와 세션 로그에 있다."),
  table(["발견한 문제", "바꾼 것", "다시 확인한 결과"], [
    ["v1은 프레임이 겹치면 고정 우선순위로 골라서, 따옴표로 강조된 호소(\"손 떨려\")를 놓침", "v2·v3: 기본 사실을 지우고 남는 표현 중 가장 강조된 것을 메인, 대등하면 서브", "59건 중 6건 변화. 아주대 소아응급 사건이 원인·책임 10→5, 부정 7→11로 결론이 바뀜 → 규칙이 결론을 바꾼다는 것을 확인"],
    ["두 Claude의 규칙 해석이 갈림 (불일치 71건)", "제안서 P-01~P-09로 정리, 규칙은 코드북 한 곳에만(D-003), v4", "v1 대 v3 메인 일치 86%, κ 0.80. 이후 규칙 변경은 코드북 버전과 결정 기록(D-xxx)으로만"],
    ["같은 제목이 주마다 다른 라벨 (\"또 즉답 피한\": 한 주는 부정, 다른 주는 사실 전달)", "v5: 약한 단서·발언·질문·제3자 반응의 경계를 정함 (H-10~H-29)", "바뀐 규칙에 걸릴 제목 1,203건만 다시 봐서 170건 수정"],
    ["v5의 대책 발표 사건 규칙이 문제–대책 구도를 놓침", "v5.1: 그 규칙만 v4로 되돌림, 언론사가 직접 쓴 평가성 꾸밈말 인정", "48건 수정. 언론사 비교 결론은 v4·v5·v5.1 모두 같음"],
    ["라벨링 토큰·시간이 너무 많이 듦", "걸러내기(확률 ≥ 0.97은 사실 전달) + 10% 표본 재검", "24%를 읽지 않고, 주별 검증에서 틀린 비율 0.8%→0.6%"],
    ["확장 첫 실행에서 48건 전부 사실 전달", "남는 표현(leftover)을 먼저 적게 하고, 팀 라벨 예시를 프롬프트에 넣음", "고친 뒤 실제 실행(GS 동해 AI 데이터센터, 주요 12곳 20건)에서 사실 전달 5·긍정 10·대응 5로 나뉨"],
    ["예시가 숫자(\"2028년\") 때문에 엉뚱한 사건에서 뽑히고 6건 전부 사실 전달", "숫자 제외, IDF 가중, 사건당 2건·사실 전달 3건 상한, 빠진 프레임 보충", "비슷한 예시가 프레임별로 고르게 들어감 (고르는 시간 약 4~10ms)"],
    ["네이버 사건 묶음이 48건에서 잘림 / 일반 기사는 같은 사건을 모름", "\"기사 더보기\" 5페이지까지 읽기 / 네이버 검색 + 제목 유사도로 같은 사건 찾기", "묶음 전체 분석. 가짜 검색 결과 9건에서 같은 사건 5건만 정확히 남음"],
    ["104건 비교에서 LLM의 JSON이 깨져 결과 0건 (제목 속 따옴표)", "항목 이름 기준으로 값을 살려 읽기 + 실패하면 한 번 재요청", "4가지 깨진 응답 중 3가지를 살림, 나머지는 안내 문구"],
    ["코드북 v5.1을 \"v5\"로 읽어 저장된 옛 결과를 재사용할 위험", "버전 정규식 수정, 프롬프트 버전 p5, 예시를 8주 6,308건으로", "확장 코드북 = docs/codebook.md v5.1 확인, 100건 비교의 예시 고르기 0.2초"],
    ["LLM이 언론사 이름을 보면 선입견이 생길 수 있음", "LLM에는 제목만 보내고, 팀 분석의 언론사 경향은 라벨이 나온 뒤 화면에만 표시 (v0.5)", "판단 입력은 그대로, 독자는 \"이번 사건 vs 평소\"를 같이 봄"],
  ], [3000, 3300, 3338], { size: 16 }),
  CAP("표 6. 문제 → 수정 → 재확인."),
];

const sec7 = [
  H1("7. 한계와 향후 과제"),
  B("**라벨의 한계:** 6,549건은 Claude silver 라벨이고, 사람 검증은 30건뿐이다. 사람끼리 κ 0.27로 판단 자체가 주관적이다. 2차 검증은 하지 않았다(D-014)."),
  B("**코드북의 한계:** 인간적 흥미 프레임(\"손 떨려 진료 못 해\" 같은 호소)이 없다. 감정 인용(억울·참담)은 갈등과 부정 사이에서 갈렸다. 평가 라벨의 약 24%는 인용 안에 근거가 있어, 언론사의 평가인지 취재원의 말인지 구분하지 못한다. 애매 사례 118건과 작업 방식 제안(W-01~W-11)은 반영하지 않았다."),
  B("**데이터 범위:** 8주, 12개 언론사, 정치·경제·사회만. 12곳 중 10곳 이상이 다룬 큰 사건만 봤다. 12곳을 동시에 비교해 우연히 한두 곳이 튈 수 있다."),
  B("**확장의 판단:** 처음 보는 사건에서 팀 라벨과 κ 0.52~0.62로, 사람–Claude 수준이지만 사건 당사자의 발언과 사건 자체의 결과를 평가로 읽는 경향이 있다(5.4절). 다음 개선은 기본 사실 단계에 \"당사자 발언 인용과 제목 절반 이상에 나오는 결과는 기본 사실\"을 예시와 함께 강조하고 같은 시험 세트로 다시 재는 것이다."),
  B("**확장의 한계:** 무료 티어 호출 한도와 서버 과부하(시험 140번 호출 중 8번은 재시도 뒤에도 실패)가 있고, 네이버 화면 구조가 바뀌면 선택자(`naver-parser.js`)를 고쳐야 한다. 로컬 Ollama는 실제로 시험하지 못했다. 독자가 이 표시를 어떻게 받아들이는지(사용자 연구)는 보지 못했다."),
  B("**향후 과제:** 사람 확인 라벨을 늘려 silver 라벨을 보정하고, 확장에서 사용자가 라벨을 고치면 그것을 팀 예시로 다시 쓰는 흐름을 만든다."),
];

const sec8 = [
  H1("8. 저장소 안내"),
  table(["무엇", "위치 (outputs/headline-framing/ 기준)"], [
    ["코드북 v5.1 (판단 규칙 원본)", "docs/codebook.md"],
    ["라벨 6,549건, 사건 233개", "silver_4w/labels_silver_4w.csv, silver_4w/events_4w.csv"],
    ["라벨링 스킬과 걸러내기", "skills/headline-frame-labeling/ (SKILL.md, scripts/prefilter.py)"],
    ["언론사 분석, 검증 30건", "experiments/analysis/RESULT.md, labeling/검증_비교.csv"],
    ["대안 모델 실험", "experiments/baseline7/, frame_classifier/, rule_labeler/, clustering/"],
    ["최종 대시보드", "pages/final_dashboard.html (내려받아 열기)"],
    ["크롬 확장과 설치 방법", "extension/ (README.md)"],
    ["확장 정확도 시험", "experiments/extension_eval/"],
    ["팀 결정과 진행 기록", "저장소 루트 context/ (DECISIONS.md, STATUS.md, logs/)"],
  ], [3600, 6038]),
  gap(120),
  P("**참고 문헌**", { after: 40 }),
  P("Entman, R. M. (1993). Framing: Toward clarification of a fractured paradigm. Journal of Communication, 43(4).", { size: 17, after: 20 }),
  P("Semetko, H. A., & Valkenburg, P. M. (2000). Framing European politics: A content analysis of press and television news. Journal of Communication, 50(2).", { size: 17, after: 20 }),
  P("Liu, S. et al. (2019). Detecting frames in news headlines and its application to analyzing news framing trends surrounding U.S. gun violence. CoNLL.", { size: 17, after: 20 }),
  P("Card, D. et al. (2015). The Media Frames Corpus. ACL.", { size: 17, after: 20 }),
];

const doc = new Document({
  styles: {
    default: { document: { run: { font: FONT, size: BODY } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 28, bold: true, color: BLUE }, paragraph: { spacing: { before: 280, after: 120 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 22, bold: true, color: INK }, paragraph: { spacing: { before: 180, after: 80 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "bul", levels: [
    { level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 240 } } } },
    { level: 1, format: LevelFormat.BULLET, text: "–", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 240 } } } },
  ] }] },
  sections: [{
    properties: { page: { size: { width: PAGE_W, height: 16838 }, margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16, color: MUTED })] })] }) },
    children: [...title, ...summary, ...sec1, ...sec2, ...sec3, ...sec4, ...sec5, ...sec6, ...sec7, ...sec8],
  }],
});

const out = path.join(HERE, "결과보고서.docx");
Packer.toBuffer(doc).then((b) => { fs.writeFileSync(out, b); console.log("→", out, ev ? "(확장 결과 포함)" : "(확장 결과 없음)"); });
