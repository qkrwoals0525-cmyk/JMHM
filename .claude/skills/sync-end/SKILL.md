---
name: sync-end
description: 팀 프로젝트 작업을 끝낼 때 이번 세션 로그를 쓰고 STATUS/DECISIONS를 갱신해 GitHub에 올린다. "/sync-end", "작업 끝", "정리해서 올려", "컨텍스트 업로드" 같은 요청에 사용.
---

# 작업 종료 동기화

1. `git config user.name` 으로 이름, `date +%Y-%m-%d_%H%M` 으로 시각을 구한다.
2. 이번 대화에서 한 일과 `git status` / `git diff --stat` 을 바탕으로
   `context/logs/<시각>_<이름>.md` 를 `context/logs/_TEMPLATE.md` 양식으로 **새로** 만든다.
   - 구체적으로: 바뀐 파일 경로, 이유, 시도했다 실패한 것까지 적는다. 다음에 읽을 Claude가 이 로그만 보고 이어갈 수 있어야 한다.
3. `context/STATUS.md` 에서 **내 섹션만** 갱신하고, 공통 "다음 할 일" 표의 상태를 고친다. 마지막 업데이트 줄도 고친다.
4. 이번에 합의된 방향이 있으면 `context/DECISIONS.md` 맨 아래에 새 번호로 추가한다. (기존 결정 변경은 사용자 확인 후)
5. 50MB 넘는 새 파일이 있으면 커밋하지 말고 사용자에게 알린다 (`find . -size +50M -not -path './.git/*'`).
6. 작성한 로그를 사용자에게 보여 주고 확인받은 뒤
   `bash scripts/ctx-sync.sh push "context: <이름> - <한 줄 요약>"` 실행.
7. 푸시 결과를 한 줄로 알린다.
