"""Ringkas hasil v2 + hitung presisi pada prevalensi nyata.

Presisi yang dilaporkan skripsi diukur pada test 50/50. Untuk pemakaian nyata
(prevalensi spam rendah), presisi dapat dihitung ulang dari TPR/FPR:

    precision(p) = p*TPR / (p*TPR + (1-p)*FPR)

Jalankan: python experiments/summarize_v2.py
"""
from __future__ import annotations

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2 = os.path.join(ROOT, "eval_results", "v2")

PREVALENCES = (0.01, 0.05, 0.10, 0.50)


def precision_at(cm: dict, p: float) -> float:
    tpr = cm["tp"] / max(cm["tp"] + cm["fn"], 1)
    fpr = cm["fp"] / max(cm["fp"] + cm["tn"], 1)
    denom = p * tpr + (1 - p) * fpr
    return 0.0 if denom == 0 else p * tpr / denom


def load_published():
    import pandas as pd
    rows = []
    for name, path in [
        ("M1", os.path.join(ROOT, "eval_results", "NB_XGB_PURE.csv")),
        ("M2", os.path.join(ROOT, "eval_results", "NB_XGB_MIX_IMPROVED.csv")),
    ]:
        df = pd.read_csv(path)
        for _, r in df.iterrows():
            rows.append({
                "metode": name,
                "model": "NB" if "Naive" in r["Algoritma"] else "XGB",
                "accuracy": float(str(r["Akurasi Total (%)"]).strip("%")),
                "cm": {
                    "tn": int(r["TN (Aktual Non-Spam - Prediksi Non-Spam)"]),
                    "fp": int(r["FP (Aktual Non-Spam - Prediksi Spam)"]),
                    "fn": int(r["FN (Aktual Spam - Prediksi Non-Spam)"]),
                    "tp": int(r["TP (Aktual Spam - Prediksi Spam)"]),
                },
            })
    return rows


def main():
    with open(os.path.join(V2, "ablation.json"), encoding="utf-8") as f:
        abl = json.load(f)

    print("=" * 78)
    print("  PREVALENSI NYATA — presisi yang bisa dijanjikan ke pengguna")
    print("=" * 78)
    print(f"{'sumber':26s} {'model':5s} " + " ".join(f'p={p:<6.0%}' for p in PREVALENCES))
    for r in load_published():
        cells = " ".join(f'{precision_at(r["cm"], p)*100:6.1f}' for p in PREVALENCES)
        print(f'{r["metode"] + " terbit (50/50)":26s} {r["model"]:5s} {cells}')
    for run in abl["runs"]:
        for key, label in (("nb", "NB"), ("xgb", "XGB")):
            cells = " ".join(f'{precision_at(run[key]["cm"], p)*100:6.1f}' for p in PREVALENCES)
            print(f'{run["config"]:26s} {label:5s} {cells}')

    print("\n" + "=" * 78)
    print("  TANGGA ABLASI (test identik, n=%d)" % abl["protocol"]["n_test"])
    print("=" * 78)
    base = {}
    for run in abl["runs"]:
        for key, label in (("nb", "CNB"), ("xgb", "XGB")):
            m = run[key]
            base.setdefault(label, m["accuracy"])
            print(f'{run["config"]:22s} {label:4s} acc={m["accuracy"]:6.2f}% '
                  f'CI=[{m["accuracy_ci95"][0]:.2f},{m["accuracy_ci95"][1]:.2f}] '
                  f'MCC={m["mcc"]:+.3f} kappa={m["kappa"]:+.3f} '
                  f'F1={m["f1_weighted"]:.2f}% thr={m["threshold"]} '
                  f'val={m["val_source"]}')

    print("\n" + "=" * 78)
    print("  McNEMAR (berpasangan pada test yang sama)")
    print("=" * 78)
    for pair, v in abl["mcnemar"].items():
        print(f'{pair}: XGB p={v["xgb"]["p_value"]:.3g} (b={v["xgb"]["b"]}, c={v["xgb"]["c"]}) | '
              f'CNB p={v["nb"]["p_value"]:.3g}')

    print("\nDRIFT:", json.dumps(abl["drift"], indent=None))


if __name__ == "__main__":
    main()
