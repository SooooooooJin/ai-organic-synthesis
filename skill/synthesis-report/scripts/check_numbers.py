#!/usr/bin/env python
"""보고서의 수치가 results/<이름>/ 의 파일에 있는 값인지 확인한다(근거 없는 수치 검출). 표준 라이브러리만 사용한다.

- 소수(예: 0.8881, 56.46)는 소수 자릿수에 맞춰 반올림한 값이 results 의 어느 수치와 같아야 한다.
- 두 자리 이상 정수(예: 142, 577)는 results 에 같은 정수가 있어야 한다. 연도(19xx, 20xx)와 URL 안의 숫자는 건너뛴다.
- 찾지 못한 수치는 줄 번호와 함께 출력하고 종료 코드 1 로 끝낸다. 이 경우 보고서가 아니라 results 에서 값을 다시 가져온다.
- 눈에 보이지 않는 문자(줄바꿈 없는 하이픈, 비분리 공백, 폭 없는 공백 등)도 함께 검출한다. 화면으로는
  보이지 않지만 이름 대조와 문자열 검색을 깨뜨리므로 보통 하이픈과 보통 공백으로 바꾼다.

사용: python check_numbers.py --report report/report.md --dir results/propranolol
"""
import argparse
import re
import sys
from pathlib import Path

DECIMAL = re.compile(r"(?<![\w.])[-−–]?(\d+\.\d+)(?![\w.])")
INTEGER = re.compile(r"(?<![\w.-])(\d{2,})(?![\w.])")
VERSION = re.compile(r"\d+\.\d+\.\d+")
URL = re.compile(r"https?://\S+")

# 보통 문자처럼 보이지만 다른 문자. 생성 모델이 섞어 넣으면 이름 대조가 조용히 실패한다.
LOOKALIKE = {
    " ": "비분리 공백 → 보통 공백",
    " ": "좁은 비분리 공백 → 보통 공백",
    "­": "소프트 하이픈 → 삭제",
    "‑": "줄바꿈 없는 하이픈 → 보통 하이픈 -",
    "​": "폭 없는 공백 → 삭제",
    "‌": "폭 없는 비결합자 → 삭제",
    "‍": "폭 없는 결합자 → 삭제",
    "⁠": "단어 결합자 → 삭제",
    "﻿": "바이트 순서 표시 → 삭제",
}


# 본문에 나오면 안 되는 표현. 부록과 용어집은 검사하지 않는다(재현 방법은 예외).
STYLE = [
    (re.compile(r"(라고|다고)\s*쓰지\s*않는다|쓰지\s*않고,?\s|라고\s*쓴다|로\s*쓴다"),
     "지시문 말투. 지시는 따르되 옮겨 적지 않고 사실만 쓴다"),
    (re.compile(r"추정하지\s*않는다|기재한다|만\s*확인하며"),
     "지시문 말투. 무엇을 썼는지가 아니라 사실을 쓴다"),
    (re.compile(r"그림\s*\d+\s*(은|는)\s|그림\s*\d+\s*참조|표\s*\d+\s*에\s*정리한다|표와\s*같이"),
     "그림·표를 가리키는 문장. 해석을 바로 쓴다"),
    (re.compile(r"names\.json|summary\.json|report_notes|tables/|input\.json|step_notes"),
     "결과 폴더의 파일 이름. 본문에 쓰지 않는다"),
    (re.compile(r"처음\s*나올\s*때|이유와\s*함께\s*적"),
     "규칙을 지켰다는 서술. 규칙은 지키되 언급하지 않는다"),
]
APPENDIX = re.compile(r"^#{1,3}\s*(부록|용어집|작성 정보)")


def style_issues(text):
    """(줄 번호, 걸린 표현, 이유, 줄 내용) 목록. 부록부터는 검사하지 않는다."""
    found = []
    for no, line in enumerate(text.splitlines(), 1):
        if APPENDIX.match(line):
            break
        for rx, why in STYLE:
            m = rx.search(line)
            if m:
                found.append((no, m.group(0).strip(), why, line.strip()))
    return found


def lookalikes(text):
    """(줄 번호, 문자 이름, 바꿀 값, 줄 내용) 목록을 돌려준다."""
    found = []
    for no, line in enumerate(text.splitlines(), 1):
        for ch in sorted(set(line) & set(LOOKALIKE)):
            found.append((no, "U+%04X" % ord(ch), LOOKALIKE[ch], line.strip()))
    return found


HEADING = re.compile(r"^(#{1,6})\s+\d+(\.\d+)*\.?\s")


def clean(line):
    # 제목의 절 번호(### 6.2 …)는 근거가 필요한 수치가 아니다.
    line = HEADING.sub(r"\1 ", line)
    line = URL.sub(" ", line)
    line = VERSION.sub(" ", line)
    return re.sub(r"\([^)\s]*\.(?:png|jpe?g|svg|gif)\)(\{width=[\d.]+\})?", " ", line)


def source_numbers(root):
    decimals, integers = [], set()
    for path in Path(root).rglob("*"):
        if path.suffix.lower() not in {".json", ".csv", ".md", ".txt"} or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        decimals += [float(x) for x in re.findall(r"\d+\.\d+", text)]
        integers |= set(re.findall(r"(?<![\w.])\d+(?![\w.])", text))

    # ASKCOS 온도는 켈빈으로만 저장된다. 보고서는 °C 로 쓰므로 환산값도 근거로 인정한다.
    # 온도로 볼 수 있는 범위(200~600 K)만 환산해 검사가 느슨해지지 않게 한다.
    kelvin = [v for v in decimals if 200.0 <= v <= 600.0]
    kelvin += [float(v) for v in integers if v.isdigit() and 200 <= int(v) <= 600]
    celsius = [v - 273.15 for v in kelvin]
    decimals += celsius
    integers |= {str(int(round(c))) for c in celsius if c >= 0}
    return decimals, integers


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--report", required=True, type=Path)
    ap.add_argument("--dir", required=True, type=Path)
    ap.add_argument("--no-integers", action="store_true", help="정수는 확인하지 않는다")
    args = ap.parse_args()

    report_text = args.report.read_text(encoding="utf-8")
    decimals, integers = source_numbers(args.dir)
    rounded = {}
    bad, checked = [], 0
    for no, raw in enumerate(report_text.splitlines(), 1):
        line = clean(raw)
        for m in DECIMAL.finditer(line):
            token = m.group(1)
            places = len(token.split(".")[1])
            table = rounded.setdefault(places, {round(v, places) for v in decimals})
            checked += 1
            if round(float(token), places) not in table:
                bad.append((no, token, raw.strip()))
        if not args.no_integers:
            for m in INTEGER.finditer(DECIMAL.sub(" ", line)):
                token = m.group(1)
                if re.fullmatch(r"(19|20)\d\d", token):
                    continue
                checked += 1
                if token not in integers:
                    bad.append((no, token, raw.strip()))
    odd = lookalikes(report_text)
    style = style_issues(report_text)
    print("확인한 수치 %d개, 근거를 찾지 못한 수치 %d개" % (checked, len(bad)))
    for no, token, text in bad:
        print("  %d줄  %s  ← %s" % (no, token, text[:90]))
    print("보이지 않는 문자 %d개" % len(odd))
    for no, code, fix in sorted({(n, c, f) for n, c, f, _ in odd}):
        print("  %d줄  %s  %s" % (no, code, fix))
    print("문체 규칙 위반 %d개" % len(style))
    for no, hit, why, text in style:
        print("  %d줄  \"%s\"  %s" % (no, hit, why))
        print("        ← %s" % text[:100])
    sys.exit(1 if bad or odd or style else 0)


if __name__ == "__main__":
    main()
