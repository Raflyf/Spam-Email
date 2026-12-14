"""Run pembanding: adaptasi 30% (persis porsi skripsi) pada TEST yang sama.

F1 memakai adaptasi 15% karena 15% lain dialokasikan untuk validasi target.
Skripsi memakai 30% adaptasi tanpa validasi target. Agar perbandingan
apple-to-apple, run ini memakai test split yang identik (grup pertama yang
sama) dan 30% adaptasi, threshold dari validasi sumber.

Output: eval_results/v2/adapt30.json
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from spamml import config as C
from spamml import data as D
from spamml import metrics as M
import experiments.run_v2_ablation as AB


def main():
    source = AB.load_source()
    pool = D.load_pool()
    cap = min(pool.per_class_unique.values())
    target = D.balanced_sample(pool, n_per_class=cap, seed=C.SEED_V1)

    # Fraksi yang sama untuk test; sisa 30% jadi adaptasi (tanpa val target).
    parts = D.group_split(target, {"test": 0.70, "adapt": 0.30}, seed=C.SEED_V1)
    print(f"[data] test={len(parts['test'])} adapt={len(parts['adapt'])} "
          f"(label test={parts['test']['Label'].value_counts().to_dict()})")

    rng = np.random.RandomState(C.SEED_V1)
    tr_idx, val_idx = [], []
    for label in (0, 1):
        idx = source.index[source["Label"] == label].to_numpy().copy()
        rng.shuffle(idx)
        n_val = int(len(idx) * 0.15)
        val_idx.extend(idx[:n_val])
        tr_idx.extend(idx[n_val:])

    # run_one menuntut kunci "val"; karena val_source='source', kunci ini tidak
    # dipakai untuk tuning. Isi dengan test agar tidak ada transform 0 baris.
    parts = dict(parts)
    parts["val"] = parts["test"]

    res = AB.run_one("F1b_adapt30_M1cfg", source, np.array(tr_idx), np.array(val_idx),
                     parts, C.M1_FEAT, C.M1_XGB, "m1", C.THRESH_M1,
                     adapt=True, val_source="source")
    preds = res.pop("_pred")
    out = {"protocol": {"test": len(parts["test"]), "adapt": len(parts["adapt"]),
                        "adapt_weight": C.ADAPT_WEIGHT_V1, "val_source": "source",
                        "config": "M1 feat + M1 xgb + adapt 30%"},
           "result": res}
    os.makedirs(os.path.join(ROOT, "eval_results", "v2"), exist_ok=True)
    with open(os.path.join(ROOT, "eval_results", "v2", "adapt30.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print(f"CNB acc={res['nb']['accuracy']:.2f}% CI={res['nb']['accuracy_ci95']}")
    print(f"XGB acc={res['xgb']['accuracy']:.2f}% CI={res['xgb']['accuracy_ci95']} "
          f"MCC={res['xgb']['mcc']:+.3f} thr={res['xgb']['threshold']} "
          f"best_iter={res['xgb']['best_iteration']}")
    print("cm xgb", res["xgb"]["cm"], "cm nb", res["nb"]["cm"])

    # McNemar vs F0 (M1 murni) pada test yang sama bila tersedia.
    abl_path = os.path.join(ROOT, "eval_results", "v2", "ablation.json")
    if os.path.exists(abl_path):
        with open(abl_path, encoding="utf-8") as f:
            abl = json.load(f)
        print("baseline F0 XGB:", abl["runs"][0]["xgb"]["accuracy"])


if __name__ == "__main__":
    main()
