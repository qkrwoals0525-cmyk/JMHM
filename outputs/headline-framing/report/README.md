# 결과보고서 (기말 프로젝트, 12/8 21:00 제출)

평가 안내(eClass「Project Evaluation Guideline」): GitHub 링크 + 결과보고서(10쪽 이내)를 사이버캠퍼스에 제출. 교수자 평가는 **문제·AI 활용·검증·개선** 네 항목. 보고서는 발표를 보충하는 자료(그림, 실제 프롬프트, 상세 분석·평가 결과).

| 파일 | 내용 |
|---|---|
| `결과보고서.docx` | 제출본 (표지: 학번 20260363 · 20260394, 팀명 없음) |
| `build_report.js` | 보고서 본문과 표. 고친 뒤 다시 만들기 |
| `make_figures.py` | 그림 1(전체 흐름)·2(언론사별)·3(확장 정확도) → `figures/` |

## 다시 만들기
```
cd outputs/headline-framing/report
npm install --no-save docx@9
python ../experiments/extension_eval/summarize.py   # 확장 시험 결과 요약 (있을 때)
python make_figures.py
node build_report.js
```

## 담당
- 보고서: 재민 (분석 부분은 훈민의 `experiments/analysis/RESULT.md`, 코드북, 로그를 옮김)
- 발표자료: 훈민
