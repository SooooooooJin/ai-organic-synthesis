"""worker_*.py 공통: 입력 읽기, 원본 저장, 수율 적용 판정."""
import argparse
import json
from pathlib import Path

from rdkit import Chem

ARYL_ELECTROPHILE = Chem.MolFromSmarts("[c][Cl,Br,I,$(OS(=O)(=O)C(F)(F)F)]")
AMINE = Chem.MolFromSmarts("[NX3;H1,H2;!$(NC=O);!$(NS=O)]")
ARYL_N = Chem.MolFromSmarts("c-[NX3]")


def load():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, type=Path)
    ap.add_argument("--raw", required=True, type=Path)
    args = ap.parse_args()
    steps = json.loads((args.raw / "route_reactions.json").read_text(encoding="utf-8"))
    return args.root, args.raw, steps


def write_json(path, data):
    with open(path, "x", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def _mols(side):
    mols = [Chem.MolFromSmiles(s) for s in side.split(".")]
    if any(m is None for m in mols):
        raise SystemExit("SMILES를 읽지 못했다: %s" % side)
    return mols


def applicability(reaction_smiles):
    """(적용 가능 여부, 이유). 학습 범위(반응 유형)와 입력 구성이 모두 맞아야 True 가 된다.

    입력 구성 일치는 자동으로 확인하지 않으므로, 여기서는 True 를 내지 않는다.
    """
    in_class, has_pd = scope_check(reaction_smiles)
    if not in_class:
        return False, "반응 유형이 학습 범위(아릴 할라이드와 아민의 C-N 커플링) 밖이다."
    if not has_pd:
        return False, "C-N 커플링이지만 입력에 촉매·리간드·염기 등 학습 입력의 조건 성분이 없다."
    return False, "C-N 커플링이고 Pd 성분이 있으나 입력 구성이 학습 입력과 같은지 확인하지 않았다."


def scope_check(reaction_smiles):
    """A-2의 두 확인을 따로 돌려준다. (① 반응 유형이 학습 범위 안인가, ② 입력에 Pd 성분이 있는가)"""
    left, right = reaction_smiles.split(">>")
    reactants, products = _mols(left), _mols(right)

    def count(mols, pattern):
        return sum(len(m.GetSubstructMatches(pattern)) for m in mols)

    in_class = (count(reactants, ARYL_ELECTROPHILE) > 0 and count(reactants, AMINE) > 0
                and count(products, ARYL_N) > count(reactants, ARYL_N))
    has_pd = any(a.GetSymbol() == "Pd" for m in reactants for a in m.GetAtoms())
    return in_class, has_pd
