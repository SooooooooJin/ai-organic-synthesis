"""DRFP 지문 + 랜덤 포레스트(AstraZeneca ELN, 공식 split 0). run_models.py 가 호출한다.

설정은 reymond-group/drfp 의 scripts/training/yield_prediction_az_rf.py 를 따른다.
"""
import gzip
import pickle

import numpy as np
from drfp import DrfpEncoder
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score

from worker_common import applicability, load, write_json

root, raw, steps = load()
# 저장소에 포함된 공식 자료만 읽는다(pickle 은 임의의 파일에 쓰면 안 된다)
with gzip.open(root / "drfp/data/az/az-2048-3-true.pkl.gz", "rb") as f:
    split = pickle.load(f)[0]

x_train = np.concatenate((split["train"]["X"], split["valid"]["X"]))
y_train = np.concatenate((split["train"]["y"], split["valid"]["y"]))
x_test, y_test = split["test"]["X"], split["test"]["y"]

forest = RandomForestRegressor(n_estimators=1000, random_state=42, n_jobs=4)
forest.fit(x_train, y_train)
test_pred = forest.predict(x_test)

features = np.asarray(DrfpEncoder.encode([s["forward_reaction_smiles"] for s in steps], n_folded_length=2048,
                                         radius=3, rings=True, include_hydrogens=True), dtype=np.float32)
predicted = forest.predict(features)
per_tree = np.stack([tree.predict(features) for tree in forest.estimators_])

results = []
for i, st in enumerate(steps):
    ok, reason = applicability(st["forward_reaction_smiles"])
    results.append({
        "unique_step_id": st["unique_reaction_id"],
        "forward_reaction_smiles": st["forward_reaction_smiles"],
        "reaction_class": st.get("supported_reaction_class"),
        "raw_model_output_percent": float(predicted[i]),
        "tree_prediction_standard_deviation_percentage_points": float(per_tree[:, i].std()),
        "applicable_as_yield_prediction": ok,
        "applicability_reason": reason,
    })

write_json(raw / "drfp_heldout_metrics.json", {
    "dataset": "AstraZeneca ELN (reymond-group/drfp, split 0)",
    "train_plus_validation_samples": int(len(y_train)),
    "test_samples": int(len(y_test)),
    "fingerprint_dimensions": 2048,
    "random_forest_trees": 1000,
    "drfp_random_forest_mae_percentage_points": float(mean_absolute_error(y_test, test_pred)),
    "drfp_random_forest_r2": float(r2_score(y_test, test_pred)),
    "mean_baseline_mae_percentage_points": float(mean_absolute_error(y_test, np.full(len(y_test), y_train.mean()))),
})
write_json(raw / "drfp_route_results.json", {
    "model": "DRFP 2048/radius-3/H-explicit + random forest",
    "dataset_path": "data/az/az-2048-3-true.pkl.gz",
    "route_step_results": results,
    "route_ranking_permitted": False,
})
