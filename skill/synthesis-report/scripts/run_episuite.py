#!/usr/bin/env python
"""EPI Suite 배치 출력에서 녹는점·끓는점을 읽어 조건 모델의 반응 온도와 견준다.

EPI Suite(EPIWINNT.exe)는 명령줄이 없어 배치 실행을 사람이 해야 한다. 절차는 SKILL.md 의
"EPI Suite 분석"에 적었다. 이 스크립트는 그 결과 파일(EPIBAT01.OUT)을 읽는 쪽만 한다.

하는 일.
1. 배치 출력에서 분자마다 MPBPWIN 의 끓는점과 녹는점(Selected MP)을 읽는다.
2. 단계마다 채택된 조건의 온도에서 각 반응물·생성물이 고체·액체·기체 중 무엇인지 적는다.
3. 녹는점보다 낮은 온도면 그 물질은 고체이고, 끓는점보다 높으면 기체다.

**추정값이다.** SMILES 로 배치를 돌리면 실험 데이터베이스 조회가 되지 않아 MPBPWIN 추정값만
나온다. 실험값이 필요하면 CAS 번호로 다시 돌려야 한다(메뉴 ID 47). 이 구분을 기록에 남긴다.

사용: python run_episuite.py --batch-output EPIBAT01.OUT --dir results/propranolol [--dir ...]
"""
import argparse
import json
import re
from pathlib import Path

from rdkit import Chem, RDLogger

RDLogger.DisableLog("rdApp.*")

BLOCK = re.compile(r"^SMILES : (.+?)\s*$", re.MULTILINE)
BOILING = re.compile(r"^Boiling Point:\s*(-?[\d.]+) deg C \((.+?)\)", re.MULTILINE)
SELECTED_MP = re.compile(r"^  Selected MP:\s*(-?[\d.]+) deg C \((.+?)\)", re.MULTILINE)
MEAN_MP = re.compile(r"^Mean Melt Pt :\s*(-?[\d.]+) deg C \((.+?)\)", re.MULTILINE)
SINGLE_MP = re.compile(r"^Melting Point:\s*(-?[\d.]+) deg C \((.+?)\)", re.MULTILINE)
EXPERIMENTAL = re.compile(r"^  Exper Database:\s*(.+?)\s*$", re.MULTILINE)


def normalise(smiles):
    """EPI 가 되돌려 쓴 SMILES 를 대조할 수 있는 형태로 바꾼다.

    EPI 는 원소를 대문자로 쓰고(CL, BR) **고리 번호를 다시 매기며** 결합 기호(-)를 뺀다.
    예: Sc1ccccc1N1CCNCC1 -> Sc2ccccc2N1CCNCC1. 그래서 문자열로는 맞출 수 없고 RDKit 으로
    읽어 정규 SMILES 로 바꿔야 한다. 읽히지 않으면(EPI 가 망가뜨린 표기) None 을 돌려준다.
    """
    fixed = smiles.replace("CL", "Cl").replace("BR", "Br")
    molecule = Chem.MolFromSmiles(fixed)
    return Chem.MolToSmiles(molecule) if molecule else None


MPBP_HEADER = re.compile(r"^MPBPWIN \(v[\d.]+\) Program Results:", re.MULTILINE)
ANY_HEADER = re.compile(r"^[A-Za-z][\w \-/().]*Program Results:", re.MULTILINE)


def sections(text):
    """MPBPWIN 프로그램 결과 토막을 {SMILES: 본문} 으로 모은다.

    각 토막은 'MPBPWIN (vX) Program Results:' 에서 다음 프로그램 머리글 전까지다.
    'MPBPWIN' 으로 문자열을 쪼개면 'SUMMARY MPBPWIN v1.44' 에서도 잘려 본문이 나뉜다.
    """
    found = {}
    for match in MPBP_HEADER.finditer(text):
        following = ANY_HEADER.search(text, match.end())
        body = text[match.start():following.start() if following else len(text)]
        name = BLOCK.search(body)
        key = normalise(name.group(1)) if name else None
        if key:
            found.setdefault(key, body)
    return found


def read_values(body):
    """한 분자의 끓는점·녹는점을 읽는다."""
    boiling = BOILING.search(body)
    melting = SELECTED_MP.search(body) or MEAN_MP.search(body) or SINGLE_MP.search(body)
    experimental = EXPERIMENTAL.search(body)
    return {
        "boiling_point_C": float(boiling.group(1)) if boiling else None,
        "boiling_point_method": boiling.group(2) if boiling else None,
        "melting_point_C": float(melting.group(1)) if melting else None,
        "melting_point_method": melting.group(2) if melting else None,
        "experimental_database": (experimental.group(1) if experimental else None),
        "value_kind": "추정",
    }


def state_at(temperature, values):
    """그 온도에서의 상태. 값이 없으면 판정하지 않는다."""
    melting, boiling = values["melting_point_C"], values["boiling_point_C"]
    if temperature is None or melting is None or boiling is None:
        return None
    if temperature < melting:
        return "고체"
    if temperature >= boiling:
        return "기체"
    return "액체"


def species_of(route):
    found = {}
    for step in route:
        left, right = step["forward_reaction_smiles"].split(">>")
        entries = [(Chem.MolToSmiles(Chem.MolFromSmiles(part)), "반응물") for part in left.split(".")]
        entries += [(Chem.MolToSmiles(Chem.MolFromSmiles(part)), "생성물") for part in right.split(".")]
        found[step["unique_reaction_id"]] = entries
    return found


def adopted_temperature(conditions, step_id):
    """그 단계에서 채택된 ASKCOS 후보의 온도. 없으면 (None, None)."""
    for candidate in (conditions or {}).get(step_id, {}).get("askcos", []):
        if candidate.get("adoption") == "채택":
            return candidate.get("temperature_C"), candidate.get("rank")
    return None, None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--batch-output", required=True, type=Path)
    ap.add_argument("--dir", required=True, type=Path, nargs="+")
    args = ap.parse_args()

    text = args.batch_output.read_text(encoding="utf-8", errors="replace")
    blocks = sections(text)
    print("배치 출력에서 분자 %d개를 읽었다" % len(blocks))

    for directory in args.dir:
        route = json.loads((directory / "raw" / "route_reactions.json").read_text(encoding="utf-8"))
        summary_path = directory / "summary.json"
        conditions = json.loads(summary_path.read_text(encoding="utf-8")).get("conditions") \
            if summary_path.exists() else None

        steps, missing = [], []
        kept = {}
        for step_id, entries in species_of(route).items():
            temperature, rank = adopted_temperature(conditions, step_id)
            rows = []
            for smiles, role in entries:
                body = blocks.get(smiles)
                if body is None:
                    missing.append(smiles)
                    rows.append({"smiles": smiles, "role": role, "status": "배치 출력에 없음"})
                    continue
                kept[smiles] = body
                values = read_values(body)
                rows.append(dict(values, smiles=smiles, role=role,
                                 state_at_condition_temperature=state_at(temperature, values),
                                 status="ok"))
            steps.append({"step": step_id, "condition_temperature_C": temperature,
                          "condition_rank": rank, "species": rows})

        report = {
            "substance": directory.name,
            "source": "EPI Suite 4.11 (MPBPWIN v1.43/1.44), SMILES 배치 실행",
            "note": ("SMILES 배치는 실험 데이터베이스를 조회하지 않아 모두 추정값이다. "
                     "실험값이 필요하면 CAS 번호로 다시 돌린다."),
            "steps": steps,
            "missing_from_batch": sorted(set(missing)),
        }
        extra = directory / "extra"
        extra.mkdir(exist_ok=True)
        (extra / "episuite_mpbp.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                                                  encoding="utf-8")
        (extra / "episuite_mpbp.txt").write_text(
            "\n".join("MPBPWIN" + body for body in kept.values()), encoding="utf-8")

        print("\n[%s]" % directory.name)
        for step in steps:
            print("  %s (조건 온도 %s)" % (step["step"],
                                      "미기록" if step["condition_temperature_C"] is None
                                      else "%.2f도" % step["condition_temperature_C"]))
            for row in step["species"]:
                if row["status"] != "ok":
                    print("     %s %s: %s" % (row["role"], row["smiles"], row["status"]))
                    continue
                print("     %s %s: 녹는점 %s, 끓는점 %s -> %s"
                      % (row["role"], row["smiles"],
                         "미기록" if row["melting_point_C"] is None else "%.1f도" % row["melting_point_C"],
                         "미기록" if row["boiling_point_C"] is None else "%.1f도" % row["boiling_point_C"],
                         row["state_at_condition_temperature"] or "판정 안 함"))
        if report["missing_from_batch"]:
            print("  배치 출력에 없는 분자: %s" % ", ".join(report["missing_from_batch"]))


if __name__ == "__main__":
    main()
