#!/usr/bin/env python
"""같은 입력으로 조건·수율 모델을 여러 번 실행해 결과가 같은지 확인한다(재현성 검사).

보존된 원본(results/<이름>/raw/)은 건드리지 않는다. 실행마다 임시 폴더를 만들고 그 안에
route_reactions.json 만 복사해 워커를 돌린 뒤, 출력 파일을 1회차와 대조한다.

- 바이트까지 같으면 '동일'이다.
- 다르면 수치를 항목별로 꺼내 최대 차이를 적는다. 수치가 아닌 항목이 바뀌면 그 항목 이름을 적는다.
- 수치 차이가 보고서 표기 자릿수(소수 둘째 자리, 0.005)보다 작으면 '표기 자릿수에서 동일'로 따로 적는다.
  병렬 계산은 더하는 순서가 실행마다 달라져 마지막 자리가 흔들린다. 이것과 값이 실제로 바뀐 것을
  같은 말로 적으면 보고서에서 한쪽을 한계로 잘못 쓰게 된다.
- 기존 원본과도 대조한다. 보고서가 인용하는 값이 지금 다시 돌려도 나오는 값인지 확인하기 위해서다.

판정은 하지 않는다. 같았는지 달랐는지와 차이의 크기만 적는다. 차이가 있을 때 그 원인(난수,
스레드 수, 입력 순서 등)은 이 스크립트가 알 수 없으므로 쓰지 않는다.

ASKCOS 는 로컬 서버(기본 http://localhost:9901, ASKCOS_URL 로 바꾼다)가 떠 있어야 검사한다.
서버가 꺼져 있으면 그 모델만 error 로 기록하고 나머지는 계속한다.

사용: python check_rerun.py --dir results/imatinib --models-root <폴더> --runs 3
     python check_rerun.py --dir results/imatinib --runs 2 --only yieldbert
     python check_rerun.py --dir results/imatinib --runs 3 --only askcos   # 모델 폴더 없이 된다
"""
import argparse
import csv
import datetime
import io
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from run_models import OUTPUTS, model_python, run_askcos

SCRIPTS = Path(__file__).resolve().parent
WORKERS = ("askcos", "parrot", "yieldbert", "drfp")
SERVER_ONLY = ("askcos",)  # 로컬 서버로 추론한다. 모델 폴더도 가상환경도 쓰지 않는다
# 보고서는 수치를 소수 둘째 자리까지 쓴다. 그 자리에서 값이 바뀌지 않으면 보고서는 같은 값을 쓴다.
REPORT_PRECISION = 0.005


def numbers_in(data, prefix=""):
    """JSON 안의 수치를 {경로: 값} 으로 펼친다. 불리언은 수치로 보지 않는다."""
    found = {}
    if isinstance(data, dict):
        for key, value in data.items():
            found.update(numbers_in(value, "%s.%s" % (prefix, key) if prefix else str(key)))
    elif isinstance(data, list):
        for i, value in enumerate(data):
            found.update(numbers_in(value, "%s[%d]" % (prefix, i)))
    elif isinstance(data, bool):
        pass
    elif isinstance(data, (int, float)):
        found[prefix] = float(data)
    return found


def numbers_in_csv(text):
    """CSV 의 수치 칸을 {행,열: 값} 으로 펼친다."""
    found = {}
    rows = list(csv.reader(io.StringIO(text)))
    header = rows[0] if rows else []
    for r, row in enumerate(rows[1:], 1):
        for c, cell in enumerate(row):
            try:
                found["%d행 %s" % (r, header[c] if c < len(header) else "열%d" % c)] = float(cell)
            except ValueError:
                continue
    return found


def other_values(data, prefix=""):
    """수치가 아닌 항목을 {경로: 값} 으로 펼친다."""
    found = {}
    if isinstance(data, dict):
        for key, value in data.items():
            found.update(other_values(value, "%s.%s" % (prefix, key) if prefix else str(key)))
    elif isinstance(data, list):
        for i, value in enumerate(data):
            found.update(other_values(value, "%s[%d]" % (prefix, i)))
    elif not isinstance(data, (int, float)) or isinstance(data, bool):
        found[prefix] = data
    return found


def compare(reference_text, text, name):
    """(바이트까지 동일, 최대 수치 차이, 달라진 항목 목록, 보고서 표기 자릿수에서 동일)."""
    if reference_text == text:
        return True, 0.0, [], True
    if name.endswith(".csv"):
        before, after = numbers_in_csv(reference_text), numbers_in_csv(text)
        changed_text = []
    else:
        try:
            a, b = json.loads(reference_text), json.loads(text)
        except json.JSONDecodeError:
            return False, None, ["JSON 으로 읽지 못했다"], False
        before, after = numbers_in(a), numbers_in(b)
        text_a, text_b = other_values(a), other_values(b)
        changed_text = sorted(k for k in set(text_a) | set(text_b) if text_a.get(k) != text_b.get(k))
    gaps = {k: abs(before[k] - after[k]) for k in set(before) & set(after)}
    missing = sorted(set(before) ^ set(after))
    worst = max(gaps.values()) if gaps else 0.0
    where = [k for k, v in sorted(gaps.items(), key=lambda kv: -kv[1]) if v][:5]
    rounds_same = not changed_text and not missing and worst <= REPORT_PRECISION
    return False, worst, changed_text + ["없거나 새로 생긴 항목: " + ", ".join(missing[:5])] * bool(missing) \
        + (["수치가 가장 많이 달라진 항목: " + ", ".join(where)] if where else []), rounds_same


def run_once(name, root, work, steps):
    """임시 raw 폴더에서 한 번 실행하고 {출력 파일 이름: 내용} 을 돌려준다."""
    work.mkdir(parents=True)
    shutil.copy2(SOURCE_STEPS, work / "route_reactions.json")
    if name in SERVER_ONLY:
        run_askcos(steps, work)
        return {n: (work / n).read_text(encoding="utf-8") for n in OUTPUTS[name]}
    command = [model_python(name, root), "-B", "-X", "utf8", str(SCRIPTS / ("worker_%s.py" % name)),
               "--root", str(root), "--raw", str(work.resolve())]
    log = work / "run.log"
    with open(log, "w", encoding="utf-8") as f:
        code = subprocess.run(command, stdout=f, stderr=subprocess.STDOUT, timeout=3600).returncode
    missing = [n for n in OUTPUTS[name] if not (work / n).exists()]
    if code or missing:
        tail = "\n".join(log.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-12:])
        raise RuntimeError("종료 코드 %d, 없는 출력 %s\n%s" % (code, missing, tail))
    return {n: (work / n).read_text(encoding="utf-8") for n in OUTPUTS[name]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True, type=Path)
    ap.add_argument("--models-root", type=Path)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--only", nargs="+", choices=WORKERS, default=list(WORKERS))
    ap.add_argument("--work", type=Path, help="임시 폴더(생략하면 시스템 임시 폴더)")
    args = ap.parse_args()

    import os
    root = Path(args.models_root or os.environ.get("CHEM_MODELS_ROOT", "")).resolve()
    if not root.is_dir() and any(n not in SERVER_ONLY for n in args.only):
        ap.error("--models-root 또는 CHEM_MODELS_ROOT 가 필요하다(%s 만 검사할 때는 없어도 된다)"
                 % ", ".join(SERVER_ONLY))

    global SOURCE_STEPS
    raw = args.dir / "raw"
    SOURCE_STEPS = raw / "route_reactions.json"
    if not SOURCE_STEPS.exists():
        ap.error("%s 가 없다" % SOURCE_STEPS)
    steps = json.loads(SOURCE_STEPS.read_text(encoding="utf-8"))

    base = Path(args.work) if args.work else Path(tempfile.mkdtemp(prefix="rerun_"))
    report = {"substance": args.dir.name, "runs": args.runs,
              "checked_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
              "models": {}}

    for name in args.only:
        print("[%s] %d회 실행" % (name, args.runs), flush=True)
        entry = {"status": "ok", "outputs": {}}
        try:
            texts = []
            for i in range(args.runs):
                started = datetime.datetime.now()
                texts.append(run_once(name, root, base / name / ("run%d" % (i + 1)), steps))
                print("  %d회차 %.1f초" % (i + 1, (datetime.datetime.now() - started).total_seconds()), flush=True)
        except Exception as exc:
            entry["status"] = "error"
            entry["message"] = "%s: %s" % (type(exc).__name__, exc)
            report["models"][name] = entry
            print("  실패: %s" % str(exc).splitlines()[0][:160], flush=True)
            continue

        for filename in OUTPUTS[name]:
            same_runs, rounded_same, worst, notes = True, True, 0.0, []
            for i in range(1, len(texts)):
                ok, gap, why, rounds = compare(texts[0][filename], texts[i][filename], filename)
                same_runs &= ok
                rounded_same &= rounds
                worst = max(worst, gap or 0.0)
                notes += ["%d회차: %s" % (i + 1, w) for w in why]
            out = {"identical_across_runs": same_runs, "same_at_report_precision": rounded_same,
                   "largest_numeric_gap": worst, "notes": notes}
            saved = raw / filename
            if saved.exists():
                ok, gap, why, rounds = compare(saved.read_text(encoding="utf-8"), texts[0][filename], filename)
                out["identical_to_saved_raw"] = ok
                out["same_at_report_precision_vs_saved_raw"] = rounds
                out["largest_numeric_gap_vs_saved_raw"] = gap
                out["notes_vs_saved_raw"] = why
            entry["outputs"][filename] = out

            def verdict(exact, rounds, gap):
                if exact:
                    return "동일"
                if rounds:
                    return "표기 자릿수에서 동일(최대 차이 %.1e)" % gap
                return "다름(최대 차이 %s)" % ("알 수 없음" if gap is None else "%.4g" % gap)

            print("  %s: 실행끼리 %s / 보존 원본과 %s" % (
                filename, verdict(same_runs, rounded_same, worst),
                verdict(out.get("identical_to_saved_raw"), out.get("same_at_report_precision_vs_saved_raw"),
                        out.get("largest_numeric_gap_vs_saved_raw")) if saved.exists() else "대조 안 함"),
                flush=True)
        report["models"][name] = entry

    extra = args.dir / "extra"
    extra.mkdir(exist_ok=True)
    (extra / "rerun_check.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\n기록: %s" % (extra / "rerun_check.json"))
    print("임시 폴더: %s" % base)
    failed = [n for n, e in report["models"].items() if e["status"] != "ok"]
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
