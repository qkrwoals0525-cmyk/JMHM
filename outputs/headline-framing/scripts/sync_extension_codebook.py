"""코드북(docs/codebook.md)을 크롬 확장(extension/prompt/codebook.md)으로 복사한다.

D-003: 라벨링 규칙의 원본은 docs/codebook.md 하나뿐이다. 확장의 프롬프트는 이 파일을
그대로 읽어 쓰므로, 코드북 버전을 올린 뒤에는 이 스크립트를 한 번 돌리면 된다.

    python outputs/headline-framing/scripts/sync_extension_codebook.py
"""
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]          # outputs/headline-framing
SRC = ROOT / "docs" / "codebook.md"
DST = ROOT / "extension" / "prompt" / "codebook.md"


def main() -> int:
    text = SRC.read_text(encoding="utf-8")
    m = re.search(r"^#.*\((v\d+(?:\.\d+)?)\)", text, re.M)
    if not m:
        print("코드북 첫 제목에서 버전 (v숫자)을 찾지 못했습니다:", SRC)
        return 1
    DST.parent.mkdir(parents=True, exist_ok=True)
    same = DST.exists() and DST.read_text(encoding="utf-8") == text
    shutil.copyfile(SRC, DST)
    print(f"코드북 {m.group(1)} → {DST.relative_to(ROOT)} ({'변경 없음' if same else '갱신'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
