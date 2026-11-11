#!/usr/bin/env bash
# 팀 컨텍스트 동기화
#   bash scripts/ctx-sync.sh pull              최신 받기 + 최근 변경 보기
#   bash scripts/ctx-sync.sh push "메시지"     전체 커밋 후 푸시
#   bash scripts/ctx-sync.sh recent            최근 7일 context 변경 이력
set -e
cd "$(git rev-parse --show-toplevel)"

recent() {
  echo "── 최근 7일 context 변경 ──"
  git log --since="7 days ago" --pretty=format:"%h  %an  %ar  %s" -- context/ | head -20
  echo
  echo "── 최근 로그 파일 ──"
  ls -1 context/logs/ | grep -v '^_TEMPLATE' | sort | tail -5
}

case "$1" in
  pull)
    git pull --rebase --autostash
    recent
    ;;
  push)
    msg="${2:-context: update}"
    git add -A
    git commit -m "$msg" || echo "(커밋할 변경 없음)"
    git pull --rebase --autostash
    git push
    echo "✔ 푸시 완료"
    ;;
  recent)
    recent
    ;;
  *)
    echo "사용법: bash scripts/ctx-sync.sh [pull|push \"메시지\"|recent]"
    exit 1
    ;;
esac
