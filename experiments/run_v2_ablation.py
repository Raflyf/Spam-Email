"""Tangga ablasi v2 — membuktikan sumber kenaikan performa, bukan menebak.

Semua run memakai TEST yang identik dan bebas duplikat:

  F0  Metode 1 persis (tanpa adaptasi, fitur+hyperparam M1, threshold val sumber)
  F1  F0 + adaptasi 15% bobot 8x          (hanya adaptasi yang berubah)
  F2  F1 + fitur & hyperparameter M2      (+ konfigurasi model berubah)
  F3  F2 + threshold dari val domain target (protokol v2 penuh)

Output: eval_results/v2/ablation.json + ablation.csv + drift.json
Tidak menyentuh file beku apa pun.
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, hstack

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from spamml import config as C
from spamml import data as D
from spamml import features as F
from spamml import metrics as M
from spamml import model as Mo

OUT_DIR = os.path.join(ROOT, "eval_results", "v2")
os.makedirs(OUT_DIR, exist_ok=True)

DEVICE = "cuda"
ADAPT_WEIGHT = C.ADAPT_WEIGHT_V1
TEST_FRAC, ADAPT_FRAC, VAL_FRAC = 0.70, 0.15, 0.15


def load_source():
    df = pd.read_csv(os.path.join(ROOT, "data", "emails.csv"))
    df = df.rename(columns={"spam": "Label", "text": "Text"}).dropna(subset=["Text", "Label"])
    df["Label"] = df["Label"].astype(int)
    df["group"] = D.normalize_text(df["Text"])
    return df.reset_index(drop=True)


def transform(feat_cfg, method, train_texts, parts: dict):
    word, char, (Xw_tr, Xc_tr), mats = F.build_tfidf(train_texts, parts, feat_cfg)
    X_extra_tr = F.extra_matrix(train_texts, method)
    X_tr = Mo.full_matrix(Xw_tr, Xc_tr, X_extra_tr)
    out = {}
    for name, (w, c) in mats.items():
        out[name] = {
            "word": w,
            "full": Mo.full_matrix(w, c, F.extra_matrix(parts[name], method)),
        }
    return word, char, X_tr, out


def run_one(name, source, source_tr_idx, source_val_idx, target_parts,
            feat_cfg, xgb_cfg, method, thresh_range, adapt: bool, val_source: str):
    """Satu konfigurasi: latih, tune threshold, evaluasi di test bersih."""
    t0 = time.time()
    src_tr = source.iloc[source_tr_idx]
    src_val = source.iloc[source_val_idx]

    train_df = src_tr
    sw = np.ones(len(train_df), dtype=np.float32)
    if adapt:
        adapt_df = target_parts["adapt"]
        train_df = pd.concat([src_tr[["Text", "Label"]], adapt_df[["Text", "Label"]]],
                             ignore_index=True)
        sw = np.ones(len(train_df), dtype=np.float32)
        sw[len(src_tr):] = ADAPT_WEIGHT

    parts = {
        "src_val": list(src_val["Text"]),
        "tgt_val": list(target_parts["val"]["Text"]),
        "test": list(target_parts["test"]["Text"]),
    }
    word, char, X_tr, mats = transform(feat_cfg, method, list(train_df["Text"]), parts)

    y_tr = train_df["Label"].to_numpy(np.int32)
    y_val_src = src_val["Label"].to_numpy(np.int32)
    y_val_tgt = target_parts["val"]["Label"].to_numpy(np.int32)
    y_test = target_parts["test"]["Label"].to_numpy(np.int32)

    n_word = mats["test"]["word"].shape[1]

    # ---- NB ----
    nb, selector = Mo.train_nb(X_tr[:, :n_word], y_tr, sw, feat_cfg)
    nb_prob = {
        "src_val": nb.predict_proba(selector.transform(mats["src_val"]["word"]))[:, 1],
        "tgt_val": nb.predict_proba(selector.transform(mats["tgt_val"]["word"]))[:, 1],
        "test": nb.predict_proba(selector.transform(mats["test"]["word"]))[:, 1],
    }

    # ---- XGB ----
    ratio = float((y_tr == 0).sum()) / max(float((y_tr == 1).sum()), 1.0)
    xgb = Mo.train_xgb(X_tr, y_tr, sw, mats["src_val"]["full"], y_val_src,
                       xgb_cfg, ratio, device=DEVICE)
    xgb_prob = {
        "src_val": xgb.predict_proba(mats["src_val"]["full"])[:, 1],
        "tgt_val": xgb.predict_proba(mats["tgt_val"]["full"])[:, 1],
        "test": xgb.predict_proba(mats["test"]["full"])[:, 1],
    }

    val_key = "tgt_val" if val_source == "target" else "src_val"
    y_val_used = y_val_tgt if val_key == "tgt_val" else y_val_src

    th_nb, f1_nb_val = Mo.find_threshold(nb_prob[val_key], y_val_used, *thresh_range)
    th_xgb, f1_xgb_val = Mo.find_threshold(xgb_prob[val_key], y_val_used, *thresh_range)

    nb_pred = (nb_prob["test"] >= th_nb).astype(int)
    xgb_pred = (xgb_prob["test"] >= th_xgb).astype(int)

    res_nb = M.evaluate(y_test, nb_pred, nb_prob["test"], th_nb, f"{name} / CNB")
    res_xgb = M.evaluate(y_test, xgb_pred, xgb_prob["test"], th_xgb, f"{name} / XGB")
    res_nb["val_f1"] = round(f1_nb_val * 100, 2)
    res_xgb["val_f1"] = round(f1_xgb_val * 100, 2)
    res_xgb["best_iteration"] = int(getattr(xgb, "best_iteration", -1) or -1)
    res_nb["n_train"] = int(len(train_df))
    res_xgb["n_train"] = int(len(train_df))
    res_nb["seconds"] = res_xgb["seconds"] = round(time.time() - t0, 1)
    res_nb["val_source"] = res_xgb["val_source"] = val_source
    res_nb["adapt"] = res_xgb["adapt"] = bool(adapt)

    return {
        "config": name,
        "feat": feat_cfg.name,
        "xgb_cfg": xgb_cfg.__dict__,
        "thresh_range": list(thresh_range),
        "nb": res_nb,
        "xgb": res_xgb,
        "_pred": {"nb": nb_pred, "xgb": xgb_pred, "y": y_test},
    }


def main():
    print("=" * 78)
    print("  ABLASI v2 — test identik, bebas duplikat, group-disjoint")
    print("=" * 78)

    source = load_source()
    pool = D.load_pool()
    print("\n[data] pool target:", json.dumps(pool.summary(), indent=None))

    # Balanced, dibatasi kelas minoritas yang benar-benar unik.
    cap = min(pool.per_class_unique.values())
    target = D.balanced_sample(pool, n_per_class=cap, seed=C.SEED_V1)
    parts = D.group_split(target, {"test": TEST_FRAC, "adapt": ADAPT_FRAC, "val": VAL_FRAC},
                          seed=C.SEED_V1)
    print(f"[data] balanced unique={len(target)} ({cap}/kelas) | "
          f"test={len(parts['test'])} adapt={len(parts['adapt'])} val={len(parts['val'])}")
    for k, v in parts.items():
        print(f"       {k}: label={v['Label'].value_counts().to_dict()}")

    # Split sumber tetap untuk semua run (85/15).
    rng = np.random.RandomState(C.SEED_V1)
    tr_idx, val_idx = [], []
    for label in (0, 1):
        idx = source.index[source["Label"] == label].to_numpy().copy()
        rng.shuffle(idx)
        n_val = int(len(idx) * 0.15)
        val_idx.extend(idx[:n_val])
        tr_idx.extend(idx[n_val:])
    tr_idx = np.array(tr_idx)
    val_idx = np.array(val_idx)

    # ---- Drift evidence: PSI panjang teks + overlap kosakata ----
    drift = {}
    src_len = source["Text"].str.len().to_numpy(float)
    tgt_len = pool.frame["Text"].str.len().to_numpy(float)
    drift["psi_text_length"] = round(M.psi(src_len, tgt_len), 4)
    src_tok = set()
    for t in source["Text"].head(3000):
        src_tok.update(F.preprocess(t).split())
    tgt_tok = set()
    for t in pool.frame["Text"]:
        tgt_tok.update(F.preprocess(t).split())
    drift["vocab_source"] = len(src_tok)
    drift["vocab_target"] = len(tgt_tok)
    drift["vocab_overlap"] = len(src_tok & tgt_tok)
    drift["vocab_jaccard"] = round(len(src_tok & tgt_tok) / max(len(src_tok | tgt_tok), 1), 4)
    drift["target_oov_rate_docs"] = round(float(np.mean(
        [len(set(F.preprocess(t).split()) - src_tok) > 0 for t in pool.frame["Text"]])), 4)
    print("\n[drift]", json.dumps(drift, indent=None))
    with open(os.path.join(OUT_DIR, "drift.json"), "w", encoding="utf-8") as f:
        json.dump(drift, f, indent=2)

    # ---- Tangga ablasi ----
    runs = [
        ("F0_M1_persis", C.M1_FEAT, C.M1_XGB, "m1", C.THRESH_M1, False, "source"),
        ("F1_plus_adaptasi", C.M1_FEAT, C.M1_XGB, "m1", C.THRESH_M1, True, "source"),
        ("F2_plus_config_M2", C.M2_FEAT, C.M2_XGB, "m2", C.THRESH_M2, True, "source"),
        ("F3_plus_val_target", C.M2_FEAT, C.M2_XGB, "m2", C.THRESH_M2, True, "target"),
    ]
    results, preds = [], {}
    for name, feat_cfg, xgb_cfg, method, thr, adapt, val_src in runs:
        print(f"\n[run] {name} (adapted={adapt}, val={val_src}, "
              f"thr={thr[0]}-{thr[1]}) ...", flush=True)
        r = run_one(name, source, tr_idx, val_idx, parts, feat_cfg, xgb_cfg,
                    method, thr, adapt, val_src)
        preds[name] = r.pop("_pred")
        results.append(r)
        print(f"       CNB acc={r['nb']['accuracy']:.2f}% "
              f"CI={r['nb']['accuracy_ci95']} | "
              f"XGB acc={r['xgb']['accuracy']:.2f}% CI={r['xgb']['accuracy_ci95']} "
              f"| {r['xgb']['seconds']}s", flush=True)

    # ---- McNemar berpasangan pada test yang sama ----
    stat = {}
    y = preds["F0_M1_persis"]["y"]
    for a, b in [("F0_M1_persis", "F1_plus_adaptasi"),
                 ("F1_plus_adaptasi", "F2_plus_config_M2"),
                 ("F0_M1_persis", "F3_plus_val_target"),
                 ("F2_plus_config_M2", "F3_plus_val_target")]:
        stat[f"{a}_vs_{b}"] = {
            "xgb": M.mcnemar(y, preds[a]["xgb"], preds[b]["xgb"]),
            "nb": M.mcnemar(y, preds[a]["nb"], preds[b]["nb"]),
        }
        print(f"[mcnemar] {a} vs {b}: xgb p={stat[f'{a}_vs_{b}']['xgb']['p_value']:.4g}")

    payload = {
        "protocol": {
            "test_frac": TEST_FRAC, "adapt_frac": ADAPT_FRAC, "val_frac": VAL_FRAC,
            "adapt_weight": ADAPT_WEIGHT, "seed": C.SEED_V1,
            "dedup": "normalized_text_exact", "group_split": True,
            "n_test": int(len(parts["test"])),
        },
        "pool": pool.summary(),
        "drift": drift,
        "runs": results,
        "mcnemar": stat,
    }
    with open(os.path.join(OUT_DIR, "ablation.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    rows = []
    for r in results:
        for key in ("nb", "xgb"):
            m = r[key]
            rows.append({
                "config": r["config"], "model": key.upper(),
                "n_test": m["n"], "accuracy": m["accuracy"],
                "acc_lo": m["accuracy_ci95"][0], "acc_hi": m["accuracy_ci95"][1],
                "f1_weighted": m["f1_weighted"], "mcc": m["mcc"], "kappa": m["kappa"],
                "tn": m["cm"]["tn"], "fp": m["cm"]["fp"],
                "fn": m["cm"]["fn"], "tp": m["cm"]["tp"],
                "threshold": m["threshold"], "val_source": m["val_source"],
            })
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT_DIR, "ablation.csv"), index=False)
    print("\n" + "=" * 78)
    print(df.to_string(index=False))
    print(f"\nTersimpan: {os.path.join(OUT_DIR, 'ablation.json')}")


if __name__ == "__main__":
    main()
