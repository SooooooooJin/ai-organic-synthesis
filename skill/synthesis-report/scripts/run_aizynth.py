#!/usr/bin/env python
"""AiZynthFinder 로 경로를 탐색하고 원본 파일을 results/<이름>/raw/ 에 저장한다.

두 번 탐색한다. (1) 기본 설정(USPTO 정책, ZINC 재고) (2) 채택용 탐색(--catalog 가 있으면 재고 보충).
채택 경로는 재고에서 완성되고 --min-steps 이상이며 가지가 갈라지지 않는 경로 중 순위가 가장 앞선 것이다.

저장: aizynth_plain_summary.json, aizynth_summary.json, aizynth_catalog_stock.json,
      aizynth_routes_all.json, aizynth_route.json, route_reactions.json
이미 있는 파일이 있으면 실행하지 않는다. 조건에 맞는 경로가 없으면 route_failure 로 기록한다.

사용: python run_aizynth.py --dir results/propranolol --config <config.yml> [--catalog catalog.json]
  config.yml 은 AIZYNTH_CONFIG 환경변수로도 지정한다.
  catalog.json: {"entries": [{"name", "smiles", "catalog_source", "catalog_product_id", "accessed", ...}]}
"""
import argparse
import datetime
import hashlib
import json
import os
import random
import sys
import tempfile
import time
from importlib import metadata
from pathlib import Path

import numpy as np
import rdkit
from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem

from aizynthfinder.aizynthfinder import AiZynthFinder
from aizynthfinder.context.stock import InMemoryInchiKeyQuery

SEED = 42
OUTPUTS = ("aizynth_plain_summary.json", "aizynth_summary.json", "aizynth_catalog_stock.json",
           "aizynth_routes_all.json", "aizynth_route.json", "route_reactions.json")
# 반응 유형: 이 정방향 SMARTS 로 단계의 생성물이 재현될 때만 이름을 붙인다
CLASSES = {
    "glycidyl_aryl_ether_from_epichlorohydrin":
        "[c:1][OX2H:2].Cl[CH2:3][CH:4]1[CH2:5][O:6]1>>[c:1][O:2][CH2:3][CH:4]1[CH2:5][O:6]1",
    "terminal_epoxide_amine_opening":
        "[NX3;H2,H1;!$(NC=O):1].[CH2:2]1[CH:3]([C:5])[O:4]1>>[N:1][CH2:2][CH:3]([C:5])[O:4]",
    "amide_from_ester_and_amine":
        "[NX3;H2,H1;!$(NC=O):1].[C:2](=[O:3])[OX2][CH3]>>[N:1][C:2]=[O:3]",
    "aryl_amination_with_aryl_halide":
        "[c:1][Cl,Br,I].[NX3;H2,H1;!$(NC=O):2]>>[c:1][N:2]",
}


def write_json(path, data):
    with open(path, "x", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def canonical(smiles):
    return Chem.MolToSmiles(Chem.MolFromSmiles(smiles))


def classify(reactants, product):
    target = canonical(product)
    mols = [Chem.MolFromSmiles(s) for s in reactants]
    if len(mols) == 2:
        for name, smarts in CLASSES.items():
            reaction = AllChem.ReactionFromSmarts(smarts)
            for pair in (mols, mols[::-1]):
                for products in reaction.RunReactants(tuple(pair)):
                    mol = products[0]
                    if Chem.SanitizeMol(mol, catchErrors=True) == 0 and Chem.MolToSmiles(mol) == target:
                        return name
    return "unclassified"


def linear_steps(tree):
    """경로를 역합성 순서의 단계 목록으로 바꾼다. 가지가 갈라지면 None."""
    steps, node = [], tree
    while node.get("children"):
        children = node["children"][0]["children"]
        steps.append((node["smiles"], [c["smiles"] for c in children]))
        expanded = [c for c in children if c.get("children")]
        if len(expanded) > 1:
            return None
        if not expanded:
            break
        node = expanded[0]
    return steps


def search(config, target, catalog_file, iterations, seconds, max_transforms):
    random.seed(SEED)
    np.random.seed(SEED)
    finder = AiZynthFinder(configfile=str(config))
    finder.expansion_policy.select("uspto")
    if "uspto" in finder.filter_policy.items:
        finder.filter_policy.select("uspto")
    stocks = ["zinc"]
    if catalog_file:
        finder.stock.load(InMemoryInchiKeyQuery(str(catalog_file)), "documented_catalog")
        stocks.append("documented_catalog")
    finder.stock.select(stocks)
    finder.config.search.iteration_limit = iterations
    finder.config.search.time_limit = seconds
    finder.config.search.max_transforms = max_transforms
    finder.target_smiles = target
    in_stock = finder.target_mol in finder.stock
    started = time.time()
    finder.tree_search()
    finder.build_routes()
    stats = finder.extract_statistics()
    routes = json.loads(json.dumps(finder.routes.dicts, default=str))
    scores = [dict(s) for s in finder.routes.all_scores]
    return stats, routes, scores, in_stock, stocks, round(time.time() - started, 3)


def solved(tree):
    if tree["type"] == "mol" and not tree.get("children"):
        return bool(tree.get("in_stock"))
    return all(solved(c) for c in tree["children"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True, type=Path)
    ap.add_argument("--config", type=Path, default=os.environ.get("AIZYNTH_CONFIG"))
    ap.add_argument("--catalog", type=Path, help="보충 재고 기록(JSON). 출처와 조회일이 있어야 한다")
    ap.add_argument("--iterations", type=int, default=300)
    ap.add_argument("--time-limit", type=int, default=60)
    ap.add_argument("--max-transforms", type=int, default=5)
    ap.add_argument("--min-steps", type=int, default=2)
    args = ap.parse_args()
    if not args.config or not Path(args.config).exists():
        ap.error("config.yml 이 필요하다(--config 또는 AIZYNTH_CONFIG)")
    RDLogger.DisableLog("rdApp.*")

    raw = args.dir / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    existing = [n for n in OUTPUTS if (raw / n).exists()]
    if existing:
        raise SystemExit("원본이 이미 있어 실행하지 않는다: %s" % existing)
    target = json.loads((args.dir / "input.json").read_text(encoding="utf-8"))["smiles"]
    if Chem.MolFromSmiles(target) is None:
        raise SystemExit("SMILES를 읽지 못했다: %s" % target)

    catalog = {"entries": []}
    if args.catalog:
        catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
        for entry in catalog["entries"]:
            missing = [k for k in ("name", "smiles", "catalog_source", "catalog_product_id", "accessed") if not entry.get(k)]
            if missing:
                raise SystemExit("재고 기록에 빠진 항목: %s" % missing)
            entry["inchi_key"] = Chem.MolToInchiKey(Chem.MolFromSmiles(entry["smiles"]))

    plain_stats, plain_routes, _, plain_in_stock, _, plain_time = search(args.config, target, None, 180, 30, args.max_transforms)

    with tempfile.TemporaryDirectory() as tmp:
        catalog_file = None
        if catalog["entries"]:
            catalog_file = Path(tmp) / "catalog.txt"
            catalog_file.write_text("\n".join(e["inchi_key"] for e in catalog["entries"]), encoding="utf-8")
        stats, routes, scores, in_stock, stocks, elapsed = search(
            args.config, target, catalog_file, args.iterations, args.time_limit, args.max_transforms)

    multistep = []
    for index, tree in enumerate(routes):
        steps = linear_steps(tree)
        if solved(tree) and steps and len(steps) >= args.min_steps:
            multistep.append(index)

    version = metadata.version("aizynthfinder")
    write_json(raw / "aizynth_plain_summary.json", {
        "target_smiles": target,
        "target_in_selected_stock_before_search": plain_in_stock,
        "selected_stock": "zinc",
        "selected_expansion_policy": "uspto",
        "aizynthfinder_version": version,
        "limits": {"iteration_limit": 180, "time_limit_seconds": 30, "max_transforms": args.max_transforms},
        "elapsed_seconds": plain_time,
        "statistics": plain_stats,
        "route_count_exported": len(plain_routes),
        "multistep_solved_route_indices": [i for i, t in enumerate(plain_routes)
                                           if solved(t) and len(linear_steps(t) or []) >= 2],
    })
    write_json(raw / "aizynth_catalog_stock.json", catalog)
    write_json(raw / "aizynth_routes_all.json", {"routes": routes, "scores": scores})
    selected = multistep[0] if multistep else None
    write_json(raw / "aizynth_summary.json", {
        "label": args.dir.name,
        "target_smiles": target,
        "target_in_original_stock": plain_in_stock,
        "policy": "uspto",
        "aizynthfinder_version": version,
        "rdkit_version": rdkit.__version__,
        "search_limits": {"iterations": args.iterations, "seconds": args.time_limit,
                          "max_transforms": args.max_transforms, "seed": SEED},
        "elapsed_seconds": elapsed,
        "statistics": stats,
        "route_count": len(routes),
        "stock_solved_multistep_route_count": len(multistep),
        "selected_route_index": selected,
        "selection_minimum_steps": args.min_steps,
        "selected_stock_sources": stocks,
        "catalog_entry_count": len(catalog["entries"]),
        "target_in_selected_stock_before_search": in_stock,
        "config_sha256": hashlib.sha256(Path(args.config).read_bytes()).hexdigest(),
    })

    if selected is None:
        message = "재고에서 완성되는 %d단계 이상 선형 경로가 없다(탐색한 경로 %d개)." % (args.min_steps, len(routes))
        with open(args.dir / "failures.md", "a", encoding="utf-8") as f:
            f.write("\n## aizynthfinder (route_failure)\n\n- 중단 단계: 경로 채택\n- 시각: %s\n- 내용: %s\n"
                    % (datetime.datetime.now().astimezone().isoformat(timespec="seconds"), message))
        raise SystemExit(message)

    tree = routes[selected]
    steps = linear_steps(tree)
    reactions = []
    for forward, depth in enumerate(range(len(steps), 0, -1), 1):
        product, reactants = steps[depth - 1]
        reactions.append({
            "forward_step": forward,
            "unique_reaction_id": "U%d" % depth,
            "forward_reaction_smiles": ".".join(reactants) + ">>" + product,
            "supported_reaction_class": classify(reactants, product),
            "retrosynthetic_depth": depth,
        })
    write_json(raw / "aizynth_route.json", tree)
    write_json(raw / "route_reactions.json", reactions)
    print("채택 경로 번호 %d (후보 %d개)" % (selected, len(multistep)))
    for r in reactions:
        print("  %d단계 [%s] %s" % (r["forward_step"], r["supported_reaction_class"], r["forward_reaction_smiles"]))
    sys.exit(0)


if __name__ == "__main__":
    main()
