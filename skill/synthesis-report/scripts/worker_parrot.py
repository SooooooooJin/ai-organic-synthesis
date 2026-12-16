"""Parrot USPTO 체크포인트 CPU 추론(Windows 호환 패치 포함). run_models.py 가 호출한다."""

import collections
from collections.abc import Iterable
import os
import sys
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import torch
import yaml

from worker_common import load

ROOT, RAW, STEPS = load()
PARROT = ROOT / "Parrot"
sys.path.insert(0, str(PARROT))

# SimpleTransformers 0.63.6 imports Iterable from its pre-Python 3.10 location.
if not hasattr(collections, "Iterable"):
    collections.Iterable = Iterable

def legacy_attention(query, key, value, attention_mask, dropout_probability):
    """Return the output and attention weights expected by Parrot's decoder."""
    scaled_query = query / query.size(-1) ** 0.5
    transposed_key = key.transpose(-2, -1)
    if attention_mask is None:
        scores = torch.bmm(scaled_query, transposed_key)
    else:
        scores = torch.baddbmm(attention_mask, scaled_query, transposed_key)
    weights = scores.softmax(dim=-1)
    if dropout_probability:
        weights = torch.nn.functional.dropout(weights, p=dropout_probability)
    return torch.bmm(weights, value), weights


if not hasattr(torch.nn.functional, "_scaled_dot_product_attention"):
    torch.nn.functional._scaled_dot_product_attention = legacy_attention

class LegacyDecoderLayer(torch.nn.modules.TransformerDecoderLayer):
    """Translate the upstream decoder's pre-bias positional arguments."""

    def __init__(
        self, d_model, nhead, dim_feedforward, dropout, activation,
        layer_norm_eps, batch_first, norm_first, device, dtype,
    ):
        super().__init__(
            d_model=d_model, nhead=nhead, dim_feedforward=dim_feedforward,
            dropout=dropout, activation=activation, layer_norm_eps=layer_norm_eps,
            batch_first=batch_first, norm_first=norm_first, bias=True,
            device=device, dtype=dtype,
        )


with patch.object(torch.nn.modules, "TransformerDecoderLayer", LegacyDecoderLayer):
    from models.parrot_model import ParrotConditionPredictionModel
from models.utils import caonicalize_rxn_smiles, inference_load


def main():
    output = (RAW / "parrot_raw.csv").resolve()
    originals = [step["forward_reaction_smiles"] for step in STEPS]
    reactions = [caonicalize_rxn_smiles(smiles) for smiles in originals]
    if not all(reactions):
        raise SystemExit("Parrot 이 읽지 못한 반응 SMILES 가 있다: %s" % originals)

    torch.set_num_threads(4)
    os.environ["TORCH_FORCE_WEIGHTS_ONLY_LOAD"] = "1"
    os.chdir(PARROT)
    configuration = yaml.safe_load(Path("configs/config_inference_use_uspto.yaml").read_text(encoding="utf-8"))
    model_args = configuration["model_args"]
    model_args.update(
        use_temperature=False,
        use_multiprocessing=False,
        use_multiprocessing_for_evaluation=False,
        dataloader_num_workers=0,
        wandb_project=None,
        silent=True,
    )
    mapping = inference_load(**configuration["dataset_args"])
    model_args["decoder_args"].update(tgt_vocab_size=len(mapping[0]), condition_label_mapping=mapping)
    checkpoint = model_args["best_model_dir"]
    model = ParrotConditionPredictionModel("bert", checkpoint, args=model_args, use_cuda=False)
    examples = pd.DataFrame({"text": reactions, "labels": [[0] * 7 for _ in reactions]})
    conditions, _ = model.condition_beam_search(
        examples,
        output_dir=checkpoint,
        beam=configuration["inference_args"]["beam"],
        calculate_topk_accuracy=False,
    )
    component_columns = ["catalyst1", "solvent1", "solvent2", "reagent1", "reagent2"]
    rows = []
    for reaction, candidates in zip(originals, conditions):  # collect_results 는 입력 표기로 찾는다
        for rank, (components, score) in enumerate(candidates, start=1):
            rows.append([reaction if rank == 1 else "", f"top-{rank}", *components, score])
    columns = ["rxn_smiles", "top-k", *component_columns, "scores"]
    pd.DataFrame(rows, columns=columns).round(4).to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    main()
