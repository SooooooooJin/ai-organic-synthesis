"""Yield-BERT(Buchwald-Hartwig FullCV_01) CPU 추론. run_models.py 가 호출한다."""
import sys

import pandas as pd
import torch
from rxnfp.tokenization import SmilesTokenizer
from transformers import BertConfig, BertForSequenceClassification

from worker_common import applicability, load, write_json

TRAINING_ROWS = 2767
CONTROL_ROWS = (2778, 2806, 2816)  # FullCV_01 시험 구간의 대조 3건(수업 예시와 같은 행)

root, raw, steps = load()
repo = root / "rxn_yields"
checkpoint_name = "trained_models/buchwald_hartwig/FullCV_01_split_2768/checkpoint-1730-epoch-10"
checkpoint = repo / checkpoint_name

torch.set_num_threads(4)
sheet = pd.read_excel(repo / "data/Buchwald-Hartwig/Dreher_and_Doyle_input_data.xlsx", sheet_name="FullCV_01")
train = sheet["Output"].iloc[:TRAINING_ROWS]
mean, std = float(train.mean()), float(train.std())

tokenizer = SmilesTokenizer(str(checkpoint / "vocab.txt"), do_lower_case=False)
model = BertForSequenceClassification(BertConfig.from_pretrained(checkpoint, local_files_only=True))
weights = torch.load(checkpoint / "pytorch_model.bin", map_location="cpu", weights_only=True)
weights.setdefault("bert.embeddings.position_ids", model.bert.embeddings.position_ids)
model.load_state_dict(weights)
model.eval()


def predict(reaction):
    encoded = tokenizer(reaction, truncation=True, max_length=300, return_tensors="pt")
    with torch.inference_mode():
        return model(**encoded).logits.item() * std + mean


results = []
for st in steps:
    ok, reason = applicability(st["forward_reaction_smiles"])
    results.append({
        "unique_step_id": st["unique_reaction_id"],
        "forward_reaction_smiles": st["forward_reaction_smiles"],
        "reaction_class": st.get("supported_reaction_class"),
        "raw_model_output_percent": predict(st["forward_reaction_smiles"]),
        "applicable_as_yield_prediction": ok,
        "applicability_reason": reason,
    })

sys.path.insert(0, str(repo))
from rxn_yields.data import generate_buchwald_hartwig_rxns  # noqa: E402

rows = sheet.loc[list(CONTROL_ROWS)]
controls = []
for reaction, truth in zip(generate_buchwald_hartwig_rxns(rows.copy()), rows["Output"]):
    # Yield-BERT 는 성분 나열 순서에 따라 값이 달라진다. 수업 예시와 같게 정렬해 넣는다.
    left, right = reaction.split(">>")
    reaction = ".".join(sorted(left.split("."))) + ">>" + right
    predicted = predict(reaction)
    controls.append({"reaction_smiles": reaction, "true_yield_percent": float(truth),
                     "predicted_yield_percent": predicted,
                     "absolute_error_percentage_points": abs(predicted - float(truth))})

write_json(raw / "yieldbert_route_results.json", {
    "model": "Yield-BERT Buchwald-Hartwig FullCV_01 checkpoint-1730-epoch-10",
    "checkpoint": checkpoint_name,
    "training_reaction_class": "Buchwald-Hartwig coupling",
    "train_mean_percent": mean,
    "train_std_percent": std,
    "held_out_in_domain_controls": controls,
    "route_step_results": results,
    "route_ranking_permitted": False,
})
