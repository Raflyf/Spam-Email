"""Protokol paling ketat: dedup eksak + klaster near-duplicate (Jaccard 0.8).

Perbedaan dengan run_v2_ablation.py:
  - satu baris wakil per klaster (bukan semua baris klaster),
  - split per klaster -> test/adapt/val bebas paraphrase,
  - dijalankan hanya untuk dua titik: F0 (tanpa adaptasi) dan F3 (terbaik).

Output: eval_results/v2/strict.json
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
import experiments.run_v2_ablation as AB


def build_strict_pool(pool):
    """Dedup eksak (sudah) + klaster near-duplicate, satu wakil per klaster."""
    df = pool.frame.copy()
    df = D.merge_near_duplicates(df, jaccard_threshold=0.8)
    # satu wakil per klaster per label (label per klaster sudah konsisten)
    reps = df.groupby("group", sort=False).first().reset_index()
    return reps


def main():
    source = AB.load_source()
    pool = D.load_pool()
    reps = build_strict_pool(pool)
    print(f"[strict] unique exact={pool.n_unique} -> clusters={len(reps)} "
          f"({reps['Label'].value_counts().to_dict()})")

    # balanced per kelas pada level klaster
    cap = int(reps.groupby("Label").size().min())
    rng = np.random.RandomState(C.SEED_V1)
    picks = []
    for label in (0, 1):
        idx = reps.index[reps["Label"] == label].to_numpy().copy()
        rng.shuffle(idx)
        picks.extend(idx[:cap])
    target = reps.loc[sorted(picks)].sample(frac=1.0, random_state=C.SEED_V1).reset_index(drop=True)
    parts = D.group_split(target, {"test": 0.70, "adapt": 0.15, "val": 0.15}, seed=C.SEED_V1)
    print(f"[strict] balanced clusters={len(target)} ({cap}/kelas) | "
          f"test={len(parts['test'])} adapt={len(parts['adapt'])} val={len(parts['val'])}")

    # verifikasi tidak ada klaster yang muncul di dua bagian
    assert not (set(parts["test"]["group"]) & set(parts["adapt"]["group"]))
    assert not (set(parts["test"]["group"]) & set(parts["val"]["group"]))

    rng = np.random.RandomState(C.SEED_V1)
    tr_idx, val_idx = [], []
    for label in (0, 1):
        idx = source.index[source["Label"] == label].to_numpy().copy()
        rng.shuffle(idx)
        n_val = int(len(idx) * 0.15)
        val_idx.extend(idx[:n_val])
        tr_idx.extend(idx[n_val:])
    tr_idx, val_idx = np.array(tr_idx), np.array(val_idx)

    runs = [
        ("S0_M1_persis", C.M1_FEAT, C.M1_XGB, "m1", C.THRESH_M1, False, "source"),
        ("S3_best_v2", C.M2_FEAT, C.M2_XGB, "m2", C.THRESH_M2, True, "target"),
    ]
    results, preds = [], {}
    for name, feat, xgb_cfg, method, thr, adapt, val_src in runs:
        print(f"\n[run] {name} ...", flush=True)
        r = AB.run_one(name, source, tr_idx, val_idx, parts, feat, xgb_cfg,
                       method, thr, adapt, val_src)
        preds[name] = r.pop("_pred")
        results.append(r)
        print(f"  CNB={r['nb']['accuracy']:.2f}% XGB={r['xgb']['accuracy']:.2f}% "
              f"CI={r['xgb']['accuracy_ci95']} ({r['xgb']['seconds']}s)", flush=True)

    from spamml import metrics as M
    mc = M.mcnemar(preds["S0_M1_persis"]["y"],
                   preds["S0_M1_persis"]["xgb"], preds["S3_best_v2"]["xgb"])
    print(f"[mcnemar] S0 vs S3 xgb p={mc['p_value']:.3g} (b={mc['b']}, c={mc['c']})")

    payload = {
        "protocol": {
            "dedup": "exact + near-duplicate cluster (jaccard>=0.8, 5-word shingles)",
            "one_row_per_cluster": True,
            "group_split": True,
            "n_test": int(len(parts["test"])),
            "n_adapt": int(len(parts["adapt"])),
            "n_val": int(len(parts["val"])),
            "adapt_weight": C.ADAPT_WEIGHT_V1,
            "seed": C.SEED_V1,
        },
        "pool": {"exact_unique": pool.n_unique, "clusters": len(reps),
                 "clusters_per_class": reps["Label"].value_counts().to_dict()},
        "runs": results,
        "mcnemar_S0_vs_S3_xgb": mc,
    }
    with open(os.path.join(ROOT, "eval_results", "v2", "strict.json"), "w",
              encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print("tersimpan: eval_results/v2/strict.json")


if __name__ == "__main__":
    main()
