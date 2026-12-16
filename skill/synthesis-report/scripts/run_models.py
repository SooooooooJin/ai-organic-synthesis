#!/usr/bin/env python
"""단계별 반응 SMILES로 조건·수율 모델을 실행하고 원본 출력을 results/<이름>/raw/ 에 저장한다.

입력: results/<이름>/raw/route_reactions.json
  [{"forward_step": 1, "unique_reaction_id": "U1", "forward_reaction_smiles": "A.B>>C",
    "supported_reaction_class": "..."}]

원본 보존: 이미 있는 raw/ 파일은 덮어쓰지 않고 건너뛴다. 실패하면 raw 출력을 만들지 않고
failures.md 에 중단 단계와 원문 오류를 적는다. 재시도하지 않는다.

모델 위치(환경변수):
  CHEM_MODELS_ROOT   Parrot/, rxn_yields/, drfp/ 가 있는 폴더 (필수, --models-root 로도 지정)
  PARROT_PYTHON, YIELDBERT_PYTHON, DRFP_PYTHON   모델별 Python (생략하면 ROOT 아래 가상환경)
  ASKCOS_URL         로컬 ASKCOS context_recommender 주소 (기본 http://localhost:9901)

사용: python run_models.py --dir results/propranolol --models-root <폴더> [--only parrot drfp] [--quarc]
  --quarc 는 반응 SMILES를 MIT 서버(askcos.mit.edu)로 보낸다. QUARC 는 ASKCOS FP 와 다른 모델이므로
  askcos_quarc_raw.json 에 따로 저장한다.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen

SCRIPTS = Path(__file__).resolve().parent
QUARC_URL = "https://askcos.mit.edu/api/context/quarc/call-sync"
MODELS = ("askcos", "parrot", "yieldbert", "drfp")
VENVS = {"parrot": ".venv-chem-ml", "yieldbert": ".venv-chem-ml", "drfp": ".venv-drfp-win"}
OUTPUTS = {
    "askcos": ["askcos_raw.json"],
    "quarc": ["askcos_quarc_raw.json"],
    "parrot": ["parrot_raw.csv"],
    "yieldbert": ["yieldbert_route_results.json"],
    "drfp": ["drfp_route_results.json", "drfp_heldout_metrics.json"],
}


def post_json(url, payload):
    request = Request(url, data=json.dumps(payload).encode("utf-8"),
                      headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(request, timeout=120) as response:
        return json.load(response)


def write_json(path, data):
    with open(path, "x", encoding="utf-8") as f:  # "x": 기존 원본이 있으면 실패
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def run_askcos(steps, raw):
    url = os.environ.get("ASKCOS_URL", "http://localhost:9901").rstrip("/") + "/api/v2/condition/FP"
    records = []
    for st in steps:
        payload = {"smiles": st["forward_reaction_smiles"], "reagents": [], "n_conditions": 3}
        response = post_json(url, payload)
        if not isinstance(response, list) or not response:
            raise RuntimeError("%s: 예상과 다른 응답 %s" % (st["unique_reaction_id"], str(response)[:300]))
        records.append({"unique_reaction_id": st["unique_reaction_id"], "request": payload,
                        "response": response, "status": "real_inference"})
    write_json(raw / "askcos_raw.json", records)


def run_quarc(steps, raw):
    records = []
    for st in steps:
        payload = {"smiles": [st["forward_reaction_smiles"]], "top_k": 3}
        response = post_json(QUARC_URL, payload)
        result = response.get("result")
        if response.get("status_code") != 200 or not result or not result[0].get("predictions"):
            raise RuntimeError("%s: 예측 없음 %s" % (st["unique_reaction_id"], str(response)[:300]))
        records.append({"unique_reaction_id": st["unique_reaction_id"], "model": "ASKCOS QUARC",
                        "endpoint": QUARC_URL, "request": payload, "response": response})
    write_json(raw / "askcos_quarc_raw.json", records)


def model_python(name, root):
    explicit = os.environ.get(name.upper() + "_PYTHON")
    if explicit:
        return explicit
    venv = root / VENVS[name]
    for candidate in (venv / "Scripts" / "python.exe", venv / "bin" / "python"):
        if candidate.exists():
            return str(candidate)
    raise RuntimeError("%s 용 Python 을 찾지 못했다. %s_PYTHON 환경변수를 설정한다: %s" % (name, name.upper(), venv))


def run_worker(name, root, raw):
    """모델별 가상환경에서 worker 를 실행한다. 로그는 raw/logs/ 에 남긴다."""
    logs = raw / "logs"
    logs.mkdir(exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    log = logs / ("%s_%s.log" % (name, stamp))
    command = [model_python(name, root), "-B", "-X", "utf8", str(SCRIPTS / ("worker_%s.py" % name)),
               "--root", str(root), "--raw", str(raw.resolve())]
    with open(log, "w", encoding="utf-8") as f:
        code = subprocess.run(command, stdout=f, stderr=subprocess.STDOUT, timeout=3600).returncode
    missing = [n for n in OUTPUTS[name] if not (raw / n).exists()]
    if code or missing:
        tail = log.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-15:]
        raise RuntimeError("종료 코드 %d, 없는 출력 %s, 로그 %s\n%s" % (code, missing, log.name, "\n".join(tail)))


def record_failure(root_dir, name, status, message):
    now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    with open(root_dir / "failures.md", "a", encoding="utf-8") as f:
        f.write("\n## %s (%s)\n\n- 중단 단계: %s 실행\n- 시각: %s\n- 원문 오류:\n\n```\n%s\n```\n"
                % (name, status, name, now, message))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True, type=Path)
    ap.add_argument("--models-root", type=Path, default=os.environ.get("CHEM_MODELS_ROOT"))
    ap.add_argument("--only", nargs="+", choices=MODELS, default=list(MODELS))
    ap.add_argument("--quarc", action="store_true")
    args = ap.parse_args()
    if not args.models_root:
        ap.error("--models-root 또는 CHEM_MODELS_ROOT 가 필요하다")
    root = Path(args.models_root).resolve()
    raw = args.dir / "raw"
    steps = json.loads((raw / "route_reactions.json").read_text(encoding="utf-8"))
    for st in steps:
        smiles = st["forward_reaction_smiles"]
        if len(smiles.split(">>")) != 2 or not all(smiles.split(">>")):
            raise SystemExit("반응 SMILES 형식이 아니다(반응물>>생성물): %s" % smiles)

    names = list(args.only) + (["quarc"] if args.quarc else [])
    failed = 0
    for name in names:
        existing = [n for n in OUTPUTS[name] if (raw / n).exists()]
        if existing:
            print("[건너뜀] %s: 원본이 이미 있다 %s" % (name, existing))
            continue
        print("[실행] %s ..." % name, flush=True)
        try:
            if name == "askcos":
                run_askcos(steps, raw)
            elif name == "quarc":
                run_quarc(steps, raw)
            else:
                run_worker(name, root, raw)
            print("[완료] %s -> %s" % (name, ", ".join(OUTPUTS[name])))
        except Exception as exc:  # 한 모델의 실패가 다른 모델 실행을 막지 않게 한다
            failed += 1
            # 접속·환경 문제(config_error)와 모델이 답을 못 낸 경우(model_error)를 구분한다
            status = "config_error" if isinstance(exc, OSError) or "Python 을 찾지" in str(exc) \
                or "Error: No module" in str(exc) else "model_error"
            record_failure(args.dir, name, status, "%s: %s" % (type(exc).__name__, exc))
            print("[실패] %s (%s): %s" % (name, status, str(exc).splitlines()[0][:200]))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
