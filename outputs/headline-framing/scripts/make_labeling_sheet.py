"""팀원별 독립 라벨링용 엑셀 파일을 만든다 (v3 코드북 기준).

입력: data/headline-framing/pilot/headlines.csv (515건)
출력: outputs/headline-framing/labeling/라벨링_<이름>.xlsx (515건 전체)
      outputs/headline-framing/labeling/검증_<이름>.xlsx (--sample N: 사건별 비례 무작위 N건)
      data/headline-framing/pilot/verify_ids.csv (--sample로 뽑힌 id)

- 라벨링 시트에는 id, 사건, 기본 사실, 제목만 보인다 (코드북 추가 규칙 4: 언론사·일자는 보지 않는다).
- v1(Claude) 라벨은 넣지 않는다.
- 사건 안에서 제목 순서를 섞는다 (고정 시드라 두 사람 파일의 순서가 같다).

실행 (저장소 루트에서):
  python outputs/headline-framing/scripts/make_labeling_sheet.py
  python outputs/headline-framing/scripts/make_labeling_sheet.py --sample 30
"""
import csv
import random
from collections import OrderedDict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "data/headline-framing/pilot/headlines.csv"
OUT_DIR = ROOT / "outputs/headline-framing/labeling"
LABELERS = ["재민", "훈민"]
SEED = 20261113

FRAMES = ["사실 전달", "갈등", "원인·책임", "부정 결과·우려", "긍정 성과", "대응·조치", "기타"]
FRAME_DEF = {
    "사실 전달": ("기본 사실 말고는 남는 표현이 없음", "의결, 상정, 추진, 비자 발급, 강화안 발표"),
    "갈등": ("행위자 사이의 대립과 반발을 앞세움", "강행, 반발, 퇴장, 대치, 항의, 상대를 비판하는 인용"),
    "원인·책임": ("이유나 책임 주체를 밝힘 (원인 연결어나 책임 주체가 제목에 있을 때만)", "~에, ~로, ~후, 영향, 반영, 후폭풍, 책임 규명"),
    "부정 결과·우려": ("손실, 위험, 대가, 고통을 앞세움", "급락, 뜀박질, 거액 반환, 뒤늦게, 절망감, 비상, 주의보"),
    "긍정 성과": ("기록, 회복, 혜택을 앞세움", "역대 최대 실적, 첫 돌파, 회복, 다행"),
    "대응·조치": ("문제를 막거나 수습하려는 대책을 앞세움", "체불 막는다, 부정행위 형사고발, 응시정지, 사과, 협의"),
    "기타": ("어느 쪽으로도 보기 어려움", "사설의 당부 등"),
}

# (기본 사실, 출처). '확정'은 skill-test/basefacts.csv, '초안'은 Claude가 제목들을 보고 쓴 것.
BASE_FACTS = {
    "투표지 반출·부정선거론": ("올림픽공원 투표지 공개검증 종료 후 선관위로 반출(이송)", "초안"),
    "조작기소 특검법": ("조작기소 특검법안 법사위 상정·소위 의결", "초안"),
    "윤석열 선거법 2심": ("윤석열 선거법 위반 2심도 당선무효형(징역형 집행유예) 선고", "초안"),
    "김기현 명품가방 1심 무죄": ("김기현, 김건희 명품가방 관련 1심 무죄 (배우자는 벌금형)", "초안"),
    "수출 1조 달러 눈앞": ("10월까지 누적 수출 실적, 연간 수출 1조 달러 돌파 임박", "초안"),
    "퇴직연금 개편": ("퇴직연금(퇴직급여) 사외적립 의무화 대책 발표 (대책 발표 사건)", "초안"),
    "SK하이닉스 3분기 실적": ("SK하이닉스 3분기 영업이익 83조·매출 104조 원 실적 발표", "초안"),
    "821조 예산 시정연설": ("이재명 대통령, 821조 원 내년도 예산안 국회 시정연설", "초안"),
    "코스피 급락·매도 사이드카 (10.30)": ("10월 30일 코스피 장중 급락, 매도 사이드카 발동", "초안"),
    "코스피 급등·매수 사이드카 (10.28)": ("10월 28일 코스피 급등, 매수 사이드카 발동", "초안"),
    "가상자산 과세 유예": ("민주당(김민석)이 정부에 가상자산 과세 유예 공식 제안", "초안"),
    "진성준 미국 비자 논란": ("진성준 국방위원장 미국 비자 거부 후 발급", "초안"),
    "수능 AI 안경 처벌": ("교육부, 수능 스마트안경 부정행위 대책 발표 (대책 발표 사건)", "확정"),
    "10월 소비자물가": ("10월 소비자물가 2.8% 상승", "확정"),
    "주식 결제주기 단축": ("2028년부터 주식 결제주기 단축(매도 다음날 대금 수령) 대책 발표 (대책 발표 사건)", "초안"),
    "아주대 소아응급 집단사직": ("아주대 소아응급 전문의(교수) 7명 집단 사직(사의)", "확정"),
}

FONT = "맑은 고딕"
F_BASE = Font(name=FONT, size=10)
F_BOLD = Font(name=FONT, size=10, bold=True)
F_HEAD = Font(name=FONT, size=10, bold=True, color="FFFFFF")
F_TITLE = Font(name=FONT, size=14, bold=True)
F_H2 = Font(name=FONT, size=11, bold=True)
F_NOTE = Font(name=FONT, size=9, color="595959")
FILL_HEAD = PatternFill("solid", fgColor="1F3864")
FILL_INPUT = PatternFill("solid", fgColor="FFF2CC")  # 입력 칸
FILL_LOCK = PatternFill("solid", fgColor="F2F2F2")   # 보기만 하는 칸
FILL_WARN = PatternFill("solid", fgColor="F8CBAD")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="top")


def load_rows():
    with open(SRC, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    events = OrderedDict()
    for r in rows:
        events.setdefault(r["사건"], []).append(r)
    missing = set(events) - set(BASE_FACTS)
    assert not missing, f"기본 사실이 없는 사건: {missing}"
    rng = random.Random(SEED)
    ordered = []
    for ev, rs in events.items():
        rs = rs[:]
        rng.shuffle(rs)
        ordered.extend(rs)
    return events, ordered


def pick_sample(events, k, seed=SEED + 1):
    """사건마다 최소 1건, 나머지는 사건 크기에 비례(최대 나머지 방식)해서 무작위로 뽑는다."""
    total = sum(len(v) for v in events.values())
    extra = k - len(events)
    quota = {ev: 1 + int(extra * len(rs) / total) for ev, rs in events.items()}
    rema = sorted(events, key=lambda ev: -(extra * len(events[ev]) / total % 1))
    for ev in rema[: k - sum(quota.values())]:
        quota[ev] += 1
    rng = random.Random(seed)
    picked = []
    for ev, rs in events.items():
        sub = rng.sample(rs, quota[ev])
        picked.extend(sorted(sub, key=lambda r: int(r["id"])))
    rng.shuffle(picked)
    order = {ev: i for i, ev in enumerate(events)}
    picked.sort(key=lambda r: order[r["사건"]])  # 사건별로 묶되 사건 안 순서는 섞인 그대로
    return picked


def header(ws, row, labels, widths=None):
    for i, lab in enumerate(labels, 1):
        c = ws.cell(row=row, column=i, value=lab)
        c.font, c.fill, c.border = F_HEAD, FILL_HEAD, BORDER
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    if widths:
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = w


def build(labeler, events, ordered, prefix="라벨링"):
    wb = Workbook()
    guide = wb.active
    guide.title = "안내"
    lab = wb.create_sheet("라벨링")
    facts = wb.create_sheet("사건 기본 사실")
    n = len(ordered)
    last = n + 1  # 라벨링 시트 마지막 행

    # ---------- 사건 기본 사실 ----------
    header(facts, 1, ["사건", "제목 수", "기본 사실", "상태", "메모"], [34, 9, 62, 9, 40])
    for i, ev in enumerate(events, 2):
        fact, status = BASE_FACTS[ev]
        vals = [ev, f"=COUNTIF(라벨링!$C$2:$C${last},A{i})", fact, status, ""]
        for j, v in enumerate(vals, 1):
            c = facts.cell(row=i, column=j, value=v)
            c.font, c.border, c.alignment = F_BASE, BORDER, WRAP
        facts.cell(row=i, column=2).alignment = CENTER
        facts.cell(row=i, column=4).alignment = CENTER
        facts.cell(row=i, column=3).fill = FILL_INPUT
        facts.cell(row=i, column=5).fill = FILL_INPUT
    tot = len(events) + 2
    facts.cell(row=tot, column=1, value="합계").font = F_BOLD
    c = facts.cell(row=tot, column=2, value=f"=SUM(B2:B{tot - 1})")
    c.font, c.alignment = F_BOLD, CENTER
    facts.cell(row=tot + 2, column=1, value=(
        "· 상태 '확정' = skill-test/basefacts.csv에 있던 것, '초안' = Claude가 제목들을 보고 쓴 것 (2026-11-13). "
        "라벨링 전에 두 사람이 함께 확인하고, 두 파일의 기본 사실을 똑같이 맞춰 주세요.")).font = F_NOTE
    facts.cell(row=tot + 3, column=1, value=(
        "· 기본 사실을 고치면 라벨링 시트 D열에 자동으로 반영됩니다. "
        "'(대책 발표 사건)'이 붙은 사건은 코드북 추가 규칙 6을 따릅니다.")).font = F_NOTE
    facts.freeze_panes = "A2"

    # ---------- 라벨링 ----------
    cols = ["순서", "id", "사건", "기본 사실", "제목", "메인 프레임", "메인 근거", "서브 프레임", "서브 근거", "메모", "검사"]
    header(lab, 1, cols, [6, 6, 22, 30, 52, 15, 22, 15, 22, 24, 22])
    lab.row_dimensions[1].height = 22
    for i, r in enumerate(ordered, 2):
        vals = [
            i - 1,
            int(r["id"]),
            r["사건"],
            f"=IFERROR(INDEX('사건 기본 사실'!$C$2:$C${tot - 1},MATCH(C{i},'사건 기본 사실'!$A$2:$A${tot - 1},0)),\"\")",
            r["제목"],
            None, None, None, None, None,
            (f'=IF(AND(F{i}="",H{i}=""),"",'
             f'IF(F{i}="","메인 프레임 비어 있음",'
             f'IF(AND(H{i}<>"",H{i}=F{i}),"메인과 서브가 같음",'
             f'IF(AND(F{i}<>"사실 전달",G{i}=""),"메인 근거 비어 있음",'
             f'IF(AND(F{i}="사실 전달",G{i}<>""),"사실 전달은 근거 비움",'
             f'IF(AND(H{i}<>"",I{i}=""),"서브 근거 비어 있음",'
             f'IF(AND(H{i}="",I{i}<>""),"서브 프레임 비어 있음","")))))))'),
        ]
        for j, v in enumerate(vals, 1):
            c = lab.cell(row=i, column=j, value=v)
            c.font, c.border, c.alignment = F_BASE, BORDER, WRAP
            c.fill = FILL_INPUT if 6 <= j <= 10 else FILL_LOCK
        for j in (1, 2):
            lab.cell(row=i, column=j).alignment = CENTER
        lab.cell(row=i, column=11).font = Font(name=FONT, size=9, color="C00000")

    dv = DataValidation(type="list", formula1='"' + ",".join(FRAMES) + '"', allow_blank=True,
                        showErrorMessage=True, errorTitle="프레임 이름",
                        error="목록에 있는 프레임 7개 중에서 고르세요.")
    lab.add_data_validation(dv)
    dv.add(f"F2:F{last}")
    dv.add(f"H2:H{last}")
    lab.conditional_formatting.add(
        f"K2:K{last}", FormulaRule(formula=[f'LEN(K2)>0'], fill=FILL_WARN))
    lab.freeze_panes = "F2"
    lab.auto_filter.ref = f"A1:K{last}"
    lab["F1"].comment = Comment("목록에서 고르세요 (7개 중 1개).", "안내")
    lab["H1"].comment = Comment("두 프레임이 대등할 때만 (코드북 3단계의 세 조건). 헷갈리면 비워 두세요.", "안내")
    lab["G1"].comment = Comment("제목에서 그 프레임을 정한 단어를 글자 그대로 옮겨 적기. 여러 개면 ' / '로 구분.", "안내")

    # ---------- 안내 ----------
    g = guide
    g.column_dimensions["A"].width = 18
    g.column_dimensions["B"].width = 44
    g.column_dimensions["C"].width = 22
    g.column_dimensions["D"].width = 18
    g.column_dimensions["E"].width = 26
    g.column_dimensions["F"].width = 34

    def put(row, col, val, font=F_BASE, fill=None, align=WRAP, border=False):
        c = g.cell(row=row, column=col, value=val)
        c.font, c.alignment = font, align
        if fill:
            c.fill = fill
        if border:
            c.border = BORDER
        return c

    put(1, 1, "헤드라인 프레임 라벨링 (v3 코드북)", F_TITLE, align=Alignment(vertical="center"))
    put(3, 1, "라벨러", F_BOLD)
    put(3, 2, labeler, F_BOLD, FILL_INPUT, border=True)
    put(4, 1, "대상", F_BOLD)
    if prefix == "검증":
        put(4, 2, f"검증용 무작위 {n}건 (파일럿 515건 중 사건별 비례 추출). Claude 라벨과 비교해 일치도를 계산합니다.")
    else:
        put(4, 2, f"파일럿 헤드라인 {n}건, 사건 {len(events)}개 (2026-10-28 ~ 11-04)")

    put(6, 1, "진행 현황", F_H2)
    put(7, 1, "완료")
    put(7, 2, f'=COUNTIF(라벨링!F2:F{last},"?*")', align=Alignment(horizontal="left"))
    put(8, 1, "남은 제목")
    put(8, 2, f"=COUNTA(라벨링!E2:E{last})-B7", align=Alignment(horizontal="left"))
    put(9, 1, "진행률")
    c = put(9, 2, f"=IF(COUNTA(라벨링!E2:E{last})=0,0,B7/COUNTA(라벨링!E2:E{last}))", align=Alignment(horizontal="left"))
    c.number_format = "0.0%"
    put(10, 1, "검사 경고")
    put(10, 2, f'=COUNTIF(라벨링!K2:K{last},"?*")', align=Alignment(horizontal="left"))

    put(12, 1, "작업 방법", F_H2)
    steps = [
        "1. 시작 전에 '사건 기본 사실' 시트를 두 사람이 함께 확인하고 똑같이 맞춥니다. (초안 13개는 Claude가 쓴 것)",
        "2. '라벨링' 시트에서 노란 칸(F~J열)만 채웁니다. 회색 칸은 고치지 않습니다.",
        "3. 제목마다: 기본 사실을 지움 → 남은 표현을 프레임으로 바꿈 → 가장 강조된 쪽이 메인 프레임.",
        "4. 서브 프레임은 두 프레임이 대등할 때만 붙입니다 (근거가 따로 있음, 수식어가 아님, 우열이 안 갈림). 헷갈리면 비웁니다.",
        "5. 근거 칸에는 제목의 단어를 글자 그대로 옮깁니다. 메인이 '사실 전달'이면 근거는 비웁니다.",
        "6. 끝날 때까지 상대 파일과 Claude 라벨(labels_claude_v3.csv, headlines_week_v1.csv)은 보지 않습니다. 언론사도 보지 않도록 이 파일에서 뺐습니다.",
        "7. K열 '검사'에 빨간 칸이 뜨면 빠진 것이 있다는 뜻입니다. 끝나면 '검사 경고'가 0인지 확인합니다.",
        "자세한 판단 규칙과 보정용 예시: outputs/headline-framing/docs/codebook.md",
    ]
    for k, s in enumerate(steps):
        put(13 + k, 1, s)
        g.merge_cells(start_row=13 + k, start_column=1, end_row=13 + k, end_column=6)

    r0 = 13 + len(steps) + 1
    put(r0, 1, "칸 색깔", F_H2)
    put(r0 + 1, 1, "", fill=FILL_INPUT, border=True)
    put(r0 + 1, 2, "입력하는 칸 (라벨링 F~J열, 기본 사실)")
    put(r0 + 2, 1, "", fill=FILL_LOCK, border=True)
    put(r0 + 2, 2, "보기만 하는 칸")
    put(r0 + 3, 1, "", fill=FILL_WARN, border=True)
    put(r0 + 3, 2, "검사 경고 (빠진 것이 있음)")

    r1 = r0 + 5
    put(r1, 1, "입력 예시", F_H2)
    put(r1, 3, "(코드북 보정용 예시. 라벨링 시트에는 넣지 않았습니다)", F_NOTE)
    ex_head = ["기본 사실", "제목", "메인 프레임", "메인 근거", "서브 프레임", "서브 근거"]
    for j, h in enumerate(ex_head, 1):
        c = put(r1 + 1, j, h, F_HEAD, FILL_HEAD, border=True)
    examples = [
        ["수능 스마트안경 부정행위 대책 발표 (대책 발표 사건)",
         "수능 스마트안경 주의보...적발시 3년 응시금지 형사고발 추진",
         "부정 결과·우려", "주의보", "대응·조치", "적발시 3년 응시금지 형사고발"],
        ["10월 소비자물가 2.8% 상승", "10월 소비자물가 상승률 2.8% 두달 연속 2%대",
         "사실 전달", "", "", ""],
    ]
    for k, ex in enumerate(examples):
        for j, v in enumerate(ex, 1):
            put(r1 + 2 + k, j, v, border=True)

    r2 = r1 + 2 + len(examples) + 1
    put(r2, 1, "프레임 7개", F_H2)
    for j, h in enumerate(["프레임", "정의", "단서 표현", "내 메인 건수"], 1):
        put(r2 + 1, j, h, F_HEAD, FILL_HEAD, border=True)
    for k, fr in enumerate(FRAMES):
        rr = r2 + 2 + k
        put(rr, 1, fr, F_BOLD, border=True)
        put(rr, 2, FRAME_DEF[fr][0], border=True)
        put(rr, 3, FRAME_DEF[fr][1], border=True)
        put(rr, 4, f"=COUNTIF(라벨링!$F$2:$F${last},A{rr})", border=True, align=CENTER)
    rs = r2 + 2 + len(FRAMES)
    put(rs, 1, "서브가 붙은 제목", F_BOLD, border=True)
    put(rs, 4, f'=COUNTIF(라벨링!$H$2:$H${last},"?*")', border=True, align=CENTER)
    put(rs + 1, 1, "서브 비율", F_BOLD, border=True)
    c = put(rs + 1, 4, f"=IF(B7=0,0,D{rs}/B7)", border=True, align=CENTER)
    c.number_format = "0.0%"
    put(rs + 1, 5, "보통 20% 이하 (코드북)", F_NOTE)

    put(rs + 3, 1, f"만든 날: 2026-11-13 · 원본: data/headline-framing/pilot/headlines.csv · "
                   f"사건 안에서 순서를 섞었고(시드 {SEED}) 두 사람 파일의 순서는 같습니다.", F_NOTE)
    g.merge_cells(start_row=rs + 3, start_column=1, end_row=rs + 3, end_column=6)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{prefix}_{labeler}.xlsx"
    wb.save(out)
    return out


if __name__ == "__main__":
    import sys
    events, ordered = load_rows()
    if "--sample" in sys.argv:
        k = int(sys.argv[sys.argv.index("--sample") + 1])
        picked = pick_sample(events, k)
        ids_path = ROOT / "data/headline-framing/pilot/verify_ids.csv"
        with open(ids_path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "사건"])
            for r in sorted(picked, key=lambda r: int(r["id"])):
                w.writerow([r["id"], r["사건"]])
        print(ids_path)
        for name in LABELERS:
            print(build(name, events, picked, prefix="검증"))
    else:
        for name in LABELERS:
            print(build(name, events, ordered))
