#!/usr/bin/env python
"""단계 반응의 O-H 를 가진 분자에 PM6 로 pKa 를 추정하고, 채택 조건에 든 염기의 짝산 pKa 와 비교한다.

하는 일은 셋이다.
1. 전하 점검. 중성 분자를 PM6(물, COSMO)로 계산해 O-H 의 산소와 수소에 실린 전하를 적는다.
   산소가 음, 수소가 양이 아니면 그 분자는 pKa 추정에서 뺀다.
2. pKa 추정. 중성과 탈양성자 음이온의 생성 엔탈피 차이(dH)를 구하고, 실험 pKa 를 아는 기준 물질로
   만든 직선에 대입한다. **처음부터 계산되는 값이 아니라 기준 물질에 맞춘 상관식이다.** 그래서
   기준 물질의 오차(RMSE)를 함께 적고, 보고서에도 그 오차와 함께 쓴다.
3. 비교. 그 단계의 채택 조건에 염기가 있으면 염기의 짝산 pKa 와 견준다. 산의 pKa 가 짝산의 pKa 보다
   충분히 낮으면 그 염기로 양성자를 뗄 수 있다.

O-H 만 다룬다. N-H, S-H, C-H 는 기준 물질이 다르고 상관식도 달라서 넣지 않는다.

사용: python run_mopac.py --dir results/propranolol [--mopac "C:/Program Files/MOPAC/bin/mopac.exe"]
결과: results/<이름>/extra/mopac_pka.json, mopac_pka.csv
"""
import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem

RDLogger.DisableLog("rdApp.*")

# 물(H 2개)까지 포함한다. 물은 기준 물질의 기준점이므로 빠뜨리면 상관식의 위쪽이 비게 된다.
ACID_SITE = Chem.MolFromSmarts("[OX2;H1,H2]")
HEAT = re.compile(r"FINAL HEAT OF FORMATION =\s*(-?\d+\.\d+)\s*KCAL/MOL")
# PM6 + COSMO(물). 기하는 MOPAC 이 최적화한다.
KEYWORDS = "PM6 EPS=78.4 PRECISE CHARGE=%d"

# 실험 수용액 pKa 를 아는 O-H 산. 상관식을 만드는 데만 쓴다(알코올 · 페놀 · 카복실산).
REFERENCES = [
    ("물", "O", 15.70, "alcohol"),
    ("메탄올", "CO", 15.50, "alcohol"),
    ("에탄올", "CCO", 16.00, "alcohol"),
    ("2-프로판올", "CC(C)O", 17.10, "alcohol"),
    ("tert-뷰탄올", "CC(C)(C)O", 17.00, "alcohol"),
    ("2,2,2-트라이플루오로에탄올", "OCC(F)(F)F", 12.50, "alcohol"),
    ("페놀", "Oc1ccccc1", 9.95, "phenol"),
    ("4-메틸페놀", "Cc1ccc(O)cc1", 10.26, "phenol"),
    ("4-클로로페놀", "Oc1ccc(Cl)cc1", 9.38, "phenol"),
    ("4-나이트로페놀", "O=[N+]([O-])c1ccc(O)cc1", 7.15, "phenol"),
    ("폼산", "OC=O", 3.75, "acid"),
    ("아세트산", "CC(=O)O", 4.76, "acid"),
    ("벤조산", "O=C(O)c1ccccc1", 4.20, "acid"),
]

# 대상 분자 가운데 실험 pKa 가 알려진 것. 상관식에는 넣지 않고 맞는지 확인하는 데만 쓴다.
# 보고서에 쓰려면 출처를 채워야 한다. source 가 "확인 필요"인 값은 그대로 쓰지 않는다.
VALIDATION = {
    "Oc1cccc2ccccc12": {"name": "1-나프톨", "literature_pka": 9.34, "source": "확인 필요"},
    "CC(=O)Oc1ccccc1C(=O)O": {"name": "아스피린", "literature_pka": 3.49, "source": "확인 필요"},
}

# 조건에 나오는 염기와 그 짝산의 실험 pKa(수용액). 양성자를 뗄 수 있는지 견주는 기준이다.
BASES = {
    "[NaH]": ("수소화나트륨", "H2", 35.0),
    "[H-].[Na+]": ("수소화나트륨", "H2", 35.0),
    "O[Na]": ("수산화나트륨", "물", 15.70),
    "[Na+].[OH-]": ("수산화나트륨", "물", 15.70),
    "[K+].[OH-]": ("수산화칼륨", "물", 15.70),
    "O=C([O-])[O-].[K+].[K+]": ("탄산칼륨", "탄산수소 이온", 10.33),
    "O=C([O-])[O-].[Na+].[Na+]": ("탄산나트륨", "탄산수소 이온", 10.33),
    "O=C([O-])[O-].[Cs+].[Cs+]": ("탄산세슘", "탄산수소 이온", 10.33),
    "O=C(O)[O-].[Na+]": ("탄산수소나트륨", "탄산", 6.35),
    "CCN(CC)CC": ("트라이에틸아민", "트라이에틸암모늄", 10.75),
    "CC(C)N(C(C)C)CC": ("다이아이소프로필에틸아민", "짝산", 10.75),
    "c1ccncc1": ("피리딘", "피리디늄", 5.23),
    "CO[Na]": ("소듐 메톡사이드", "메탄올", 15.50),
    "CC(C)(C)O[K]": ("포타슘 tert-뷰톡사이드", "tert-뷰탄올", 17.00),
    "CC(C)(C)[O-].[K+]": ("포타슘 tert-뷰톡사이드", "tert-뷰탄올", 17.00),
    "[NH2-].[Na+]": ("소듐 아마이드", "암모니아", 38.0),
}


def canonical(smiles):
    mol = Chem.MolFromSmiles(smiles)
    return Chem.MolToSmiles(mol) if mol else None


def anion_of(smiles, site):
    """site 번째 산소에서 수소 하나를 떼어 음이온 SMILES 를 만든다."""
    mol = Chem.MolFromSmiles(smiles)
    editable = Chem.RWMol(mol)
    atom = editable.GetAtomWithIdx(site)
    if atom.GetTotalNumHs() < 1:
        return None
    atom.SetNumExplicitHs(atom.GetTotalNumHs() - 1)
    atom.SetFormalCharge(-1)
    atom.SetNoImplicit(True)
    product = editable.GetMol()
    try:
        Chem.SanitizeMol(product)
    except ValueError:
        return None
    return Chem.MolToSmiles(product)


def geometry(smiles):
    """3차원 좌표를 만든다. 씨앗을 고정해 다시 돌려도 같은 좌표가 나오게 한다."""
    mol = Chem.AddHs(Chem.MolFromSmiles(smiles))
    if AllChem.EmbedMolecule(mol, randomSeed=42, useRandomCoords=False) != 0:
        if AllChem.EmbedMolecule(mol, randomSeed=42, useRandomCoords=True) != 0:
            raise RuntimeError("3차원 좌표를 만들지 못했다: %s" % smiles)
    try:  # 음이온은 MMFF 매개변수가 없을 수 있다. 실패하면 MOPAC 의 최적화에 맡긴다.
        AllChem.MMFFOptimizeMolecule(mol, maxIters=500)
    except Exception:
        pass
    conformer = mol.GetConformer()
    lines = []
    for atom in mol.GetAtoms():
        position = conformer.GetAtomPosition(atom.GetIdx())
        lines.append("%-2s %12.6f 1 %12.6f 1 %12.6f 1"
                     % (atom.GetSymbol(), position.x, position.y, position.z))
    return lines


def charges_from(text):
    """출력에서 원자별 전하를 읽는다. 마지막으로 인쇄된 표를 쓴다."""
    blocks = text.split("NET ATOMIC CHARGES")
    if len(blocks) < 2:
        return []
    found = []
    for line in blocks[-1].splitlines():
        fields = line.split()
        if len(fields) >= 4 and fields[0].isdigit():
            try:
                found.append((fields[1], float(fields[2])))
            except ValueError:
                continue
        elif found:
            break
    return found


def run_mopac(mopac, work, label, smiles, charge):
    """PM6 로 한 종을 계산하고 (생성 엔탈피 kcal/mol, 원자별 전하) 를 돌려준다."""
    folder = work / label
    folder.mkdir(parents=True, exist_ok=True)
    deck = folder / "job.mop"
    deck.write_text("%s\n%s\n\n%s\n" % (KEYWORDS % charge, label, "\n".join(geometry(smiles))),
                    encoding="utf-8")
    finished = subprocess.run([mopac, deck.name], cwd=folder, capture_output=True, text=True, timeout=1800)
    out = folder / "job.out"
    text = out.read_text(encoding="utf-8", errors="replace") if out.exists() else finished.stdout
    match = HEAT.search(text)
    if not match:
        tail = "\n".join(text.strip().splitlines()[-12:])
        raise RuntimeError("생성 엔탈피를 찾지 못했다 (%s)\n%s" % (label, tail))
    return float(match.group(1)), charges_from(text)


def acid_sites(smiles):
    mol = Chem.MolFromSmiles(smiles)
    return [m[0] for m in mol.GetSubstructMatches(ACID_SITE)] if mol else []


def fit(points):
    """pKa = slope * dH + intercept 를 최소제곱으로 맞춘다. (기울기, 절편, R2, RMSE)."""
    n = len(points)
    mean_x = sum(p[0] for p in points) / n
    mean_y = sum(p[1] for p in points) / n
    sxx = sum((p[0] - mean_x) ** 2 for p in points)
    sxy = sum((p[0] - mean_x) * (p[1] - mean_y) for p in points)
    slope = sxy / sxx
    intercept = mean_y - slope * mean_x
    residuals = [p[1] - (slope * p[0] + intercept) for p in points]
    total = sum((p[1] - mean_y) ** 2 for p in points)
    r2 = 1 - sum(r * r for r in residuals) / total
    rmse = (sum(r * r for r in residuals) / n) ** 0.5
    return slope, intercept, r2, rmse


def species_of(route):
    """단계마다 (단계 id, 역할, SMILES) 를 모은다."""
    found = []
    for step in route:
        left, right = step["forward_reaction_smiles"].split(">>")
        for part in left.split("."):
            found.append((step["unique_reaction_id"], "반응물", part))
        for part in right.split("."):
            found.append((step["unique_reaction_id"], "생성물", part))
    return found


def bases_in(conditions, step_id):
    """그 단계의 조건 후보에 든 염기를 (채택 여부, 이름, 짝산, pKa) 로 모은다."""
    found = []
    entry = (conditions or {}).get(step_id, {})
    for candidate in entry.get("askcos", []):
        for component in candidate.get("components", []):
            key = canonical(component.get("smiles", "")) or component.get("smiles")
            if key in BASES:
                name, acid, pka = BASES[key]
                found.append({"model": "ASKCOS", "rank": candidate.get("rank"),
                              "adoption": candidate.get("adoption"), "base": name,
                              "conjugate_acid": acid, "conjugate_acid_pka": pka})
    for candidate in entry.get("parrot", []):
        for slot in (candidate.get("slots") or {}).values():
            key = canonical(slot.get("smiles", "")) or slot.get("smiles")
            if key in BASES:
                name, acid, pka = BASES[key]
                found.append({"model": "Parrot", "rank": candidate.get("rank"),
                              "adoption": candidate.get("adoption"), "base": name,
                              "conjugate_acid": acid, "conjugate_acid_pka": pka})
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True, type=Path)
    ap.add_argument("--mopac", default=os.environ.get("MOPAC_EXE", r"C:\Program Files\MOPAC\bin\mopac.exe"))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--keep", type=Path, help="계산 폴더를 남길 위치(생략하면 임시 폴더)")
    args = ap.parse_args()

    if not Path(args.mopac).exists():
        ap.error("MOPAC 실행 파일이 없다: %s (--mopac 또는 MOPAC_EXE 로 지정한다)" % args.mopac)
    route = json.loads((args.dir / "raw" / "route_reactions.json").read_text(encoding="utf-8"))
    summary_path = args.dir / "summary.json"
    conditions = json.loads(summary_path.read_text(encoding="utf-8")).get("conditions") \
        if summary_path.exists() else None

    work = Path(args.keep) if args.keep else Path(tempfile.mkdtemp(prefix="mopac_"))
    work.mkdir(parents=True, exist_ok=True)

    # 계산할 종을 모은다. 같은 분자가 여러 단계에 나와도 한 번만 계산한다.
    targets, seen = [], {}
    for step_id, role, smiles in species_of(route):
        key = canonical(smiles)
        if key is None:
            continue
        sites = acid_sites(key)
        if not sites:
            continue
        if key in seen:
            seen[key]["steps"].append({"step": step_id, "role": role})
            continue
        seen[key] = {"smiles": key, "steps": [{"step": step_id, "role": role}], "site": sites[0],
                     "multiple_sites": len(sites) > 1}
        targets.append(seen[key])

    jobs = []  # (이름, SMILES, 전하)
    for name, smiles, _pka, _kind in REFERENCES:
        anion = anion_of(canonical(smiles), acid_sites(canonical(smiles))[0])
        jobs.append(("ref_%s_neutral" % name, canonical(smiles), 0))
        jobs.append(("ref_%s_anion" % name, anion, -1))
    for i, target in enumerate(targets):
        target["anion_smiles"] = anion_of(target["smiles"], target["site"])
        jobs.append(("target_%d_neutral" % i, target["smiles"], 0))
        if target["anion_smiles"]:
            jobs.append(("target_%d_anion" % i, target["anion_smiles"], -1))

    print("PM6 계산 %d건 (기준 물질 %d개, 대상 %d개)" % (len(jobs), len(REFERENCES), len(targets)), flush=True)
    results, errors = {}, {}

    def execute(job):
        label, smiles, charge = job
        return label, run_mopac(args.mopac, work, label, smiles, charge)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for label, job in zip([j[0] for j in jobs], pool.map(lambda j: _safe(execute, j), jobs)):
            ok, value = job
            (results if ok else errors)[label] = value
    for label, message in errors.items():
        print("  실패 %s: %s" % (label, str(message).splitlines()[0][:120]), flush=True)

    # 기준 물질로 상관식을 만든다.
    points, reference_rows = [], []
    for name, smiles, pka, kind in REFERENCES:
        neutral = results.get("ref_%s_neutral" % name)
        anion = results.get("ref_%s_anion" % name)
        if not neutral or not anion:
            continue
        gap = anion[0] - neutral[0]
        points.append((gap, pka))
        reference_rows.append({"name": name, "smiles": canonical(smiles), "kind": kind,
                               "experimental_pka": pka, "deprotonation_enthalpy_kcal_per_mol": gap})
    if len(points) < 3:
        raise SystemExit("기준 물질 계산이 모자라 상관식을 만들지 못했다")
    slope, intercept, r2, rmse = fit(points)
    for row in reference_rows:
        row["fitted_pka"] = slope * row["deprotonation_enthalpy_kcal_per_mol"] + intercept
        row["error"] = row["fitted_pka"] - row["experimental_pka"]
    by_kind = {}
    for row in reference_rows:
        by_kind.setdefault(row["kind"], []).append(row["error"])
    kind_rmse = {k: (sum(e * e for e in v) / len(v)) ** 0.5 for k, v in by_kind.items()}

    # 대상 분자의 pKa 를 추정하고 전하를 점검한다.
    target_rows = []
    for i, target in enumerate(targets):
        neutral = results.get("target_%d_neutral" % i)
        anion = results.get("target_%d_anion" % i)
        row = {"smiles": target["smiles"], "steps": target["steps"],
               "multiple_acidic_sites": target["multiple_sites"]}
        if not neutral:
            row["status"] = "error"
            row["message"] = str(errors.get("target_%d_neutral" % i, "중성 계산 실패")).splitlines()[0]
            target_rows.append(row)
            continue
        charge_list = neutral[1]
        oxygen = charge_list[target["site"]][1] if target["site"] < len(charge_list) else None
        hydrogens = [c for symbol, c in charge_list if symbol == "H"]
        row["charge_check"] = {"oxygen_charge": oxygen, "most_positive_hydrogen": max(hydrogens) if hydrogens else None}
        row["charge_check_passed"] = bool(oxygen is not None and oxygen < 0 and hydrogens and max(hydrogens) > 0)
        if not anion:
            row["status"] = "anion_failed"
            row["message"] = str(errors.get("target_%d_anion" % i, "음이온을 만들지 못했다")).splitlines()[0]
            target_rows.append(row)
            continue
        gap = anion[0] - neutral[0]
        row["deprotonation_enthalpy_kcal_per_mol"] = gap
        row["estimated_pka"] = slope * gap + intercept
        row["estimate_uncertainty_rmse"] = rmse
        known = VALIDATION.get(target["smiles"])
        if known:
            row["validation"] = dict(known, error=row["estimated_pka"] - known["literature_pka"],
                                     within_rmse=abs(row["estimated_pka"] - known["literature_pka"]) <= rmse)
        row["status"] = "ok" if row["charge_check_passed"] else "charge_check_failed"
        comparisons = []
        for step in target["steps"]:
            for base in bases_in(conditions, step["step"]):
                difference = base["conjugate_acid_pka"] - row["estimated_pka"]
                comparisons.append(dict(base, step=step["step"], role=step["role"],
                                        pka_difference=difference,
                                        deprotonation_expected=difference > 2))
        row["base_comparison"] = comparisons
        target_rows.append(row)

    report = {
        "substance": args.dir.name,
        "method": "PM6, COSMO 물(EPS=78.4), MOPAC. pKa 는 기준 물질로 맞춘 상관식이며 직접 계산한 값이 아니다.",
        "correlation": {"slope": slope, "intercept": intercept, "r_squared": r2,
                        "rmse_pka_units": rmse, "rmse_by_kind": kind_rmse,
                        "reference_count": len(points)},
        "references": reference_rows,
        "targets": target_rows,
        "failures": {k: str(v).splitlines()[0] for k, v in errors.items()},
    }
    extra = args.dir / "extra"
    extra.mkdir(exist_ok=True)
    (extra / "mopac_pka.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8")
    with open(extra / "mopac_pka.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["구분", "이름 또는 SMILES", "탈양성자 엔탈피(kcal/mol)", "실험 pKa", "추정 pKa", "오차"])
        for row in reference_rows:
            writer.writerow(["기준", row["name"], "%.2f" % row["deprotonation_enthalpy_kcal_per_mol"],
                             "%.2f" % row["experimental_pka"], "%.2f" % row["fitted_pka"], "%.2f" % row["error"]])
        for row in target_rows:
            if "estimated_pka" in row:
                writer.writerow(["대상", row["smiles"], "%.2f" % row["deprotonation_enthalpy_kcal_per_mol"],
                                 "", "%.2f" % row["estimated_pka"], ""])

    print("\n상관식 pKa = %.4f x dH + %.2f (R2 %.3f, RMSE %.2f pKa 단위, 기준 %d개)"
          % (slope, intercept, r2, rmse, len(points)))
    for kind, value in sorted(kind_rmse.items()):
        print("  %s RMSE %.2f" % (kind, value))
    for row in target_rows:
        if "estimated_pka" in row:
            print("  %s -> pKa %.1f (전하 점검 %s)%s"
                  % (row["smiles"], row["estimated_pka"], "통과" if row["charge_check_passed"] else "불통과",
                     "" if "validation" not in row else
                     "  [문헌 %.2f, 오차 %+.2f, RMSE %s]"
                     % (row["validation"]["literature_pka"], row["validation"]["error"],
                        "안" if row["validation"]["within_rmse"] else "밖")))
            for comparison in row["base_comparison"]:
                print("     %s %s %d순위 %s: 짝산 pKa %.2f, 차이 %.1f -> %s"
                      % (comparison["step"], comparison["model"], comparison["rank"] or 0,
                         comparison["base"], comparison["conjugate_acid_pka"], comparison["pka_difference"],
                         "탈양성자 가능" if comparison["deprotonation_expected"] else "불리"))
        else:
            print("  %s -> %s" % (row["smiles"], row.get("message", row.get("status"))))
    print("\n기록: %s" % (extra / "mopac_pka.json"))
    if not args.keep:
        shutil.rmtree(work, ignore_errors=True)


def _safe(function, job):
    try:
        return True, function(job)[1]
    except Exception as exc:  # 한 종의 실패가 나머지 계산을 막지 않게 한다
        return False, exc


if __name__ == "__main__":
    main()
