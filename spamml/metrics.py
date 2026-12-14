"""Metrik + inferensi statistik yang dipakai audit v2.

Semua fungsi murni (tidak menulis file), deterministik dengan seed tetap.
"""
from __future__ import annotations

import math

import numpy as np
from sklearn.metrics import (
    accuracy_score, confusion_matrix, f1_score, precision_score,
    recall_score, precision_recall_fscore_support, matthews_corrcoef,
    cohen_kappa_score, average_precision_score,
)


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def bootstrap_ci(y_true, y_pred, metric_fn, n_boot: int = 2000, seed: int = 42):
    rng = np.random.RandomState(seed)
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    n = len(y_true)
    vals = np.empty(n_boot)
    for i in range(n_boot):
        idx = rng.randint(0, n, n)
        vals[i] = metric_fn(y_true[idx], y_pred[idx])
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5)))


def mcnemar(y_true, pred_a, pred_b, exact: bool = True) -> dict:
    """McNemar berpasangan: apakah model A dan B berbeda signifikan.

    exact=True memakai uji binomial dua sisi pada b vs c (n kecil).
    """
    y_true = np.asarray(y_true)
    pred_a = np.asarray(pred_a)
    pred_b = np.asarray(pred_b)
    a_ok = pred_a == y_true
    b_ok = pred_b == y_true
    b = int(np.sum(a_ok & ~b_ok))   # A benar, B salah
    c = int(np.sum(~a_ok & b_ok))   # A salah, B benar
    n = b + c
    if n == 0:
        return {"b": b, "c": c, "p_value": 1.0, "method": "degenerate"}
    if exact:
        # binomial dua sisi, p=0.5
        from math import comb
        k = min(b, c)
        p = 2 * sum(comb(n, i) for i in range(k + 1)) / (2 ** n)
        return {"b": b, "c": c, "p_value": min(1.0, p), "method": "exact_binomial"}
    stat = (abs(b - c) - 1) ** 2 / n
    from scipy.stats import chi2
    return {"b": b, "c": c, "p_value": float(1 - chi2.cdf(stat, 1)),
            "method": "chi2_continuity"}


def psi(expected: np.ndarray, actual: np.ndarray, bins: int = 10) -> float:
    """Population Stability Index antar dua distribusi numerik.

    PSI < 0.1 stabil, 0.1-0.25 pergeseran sedang, > 0.25 pergeseran besar.
    """
    expected = np.asarray(expected, dtype=float)
    actual = np.asarray(actual, dtype=float)
    edges = np.quantile(expected, np.linspace(0, 1, bins + 1))
    edges[0], edges[-1] = -np.inf, np.inf
    edges = np.unique(edges)
    e_hist, _ = np.histogram(expected, bins=edges)
    a_hist, _ = np.histogram(actual, bins=edges)
    e_pct = np.clip(e_hist / max(len(expected), 1), 1e-6, None)
    a_pct = np.clip(a_hist / max(len(actual), 1), 1e-6, None)
    return float(np.sum((a_pct - e_pct) * np.log(a_pct / e_pct)))


def evaluate(y_true, y_pred, proba=None, threshold=None, model_name="", n_boot=2000):
    """Laporan metrik lengkap + CI bootstrap + confusion matrix."""
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = (int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1]))
    n = len(y_true)

    acc = accuracy_score(y_true, y_pred)
    f1w = f1_score(y_true, y_pred, average="weighted", zero_division=0)
    prec_s, rec_s, f1_s, _ = precision_recall_fscore_support(
        y_true, y_pred, labels=[1], average=None, zero_division=0)
    prec_h, rec_h, f1_h, _ = precision_recall_fscore_support(
        y_true, y_pred, labels=[0], average=None, zero_division=0)

    lo, hi = wilson_ci(int(round(acc * n)), n)
    f1_lo, f1_hi = bootstrap_ci(
        y_true, y_pred,
        lambda a, b: f1_score(a, b, average="weighted", zero_division=0),
        n_boot=n_boot)

    out = {
        "model": model_name,
        "n": int(n),
        "threshold": None if threshold is None else round(float(threshold), 4),
        "accuracy": round(float(acc) * 100, 2),
        "accuracy_ci95": [round(lo * 100, 2), round(hi * 100, 2)],
        "precision_weighted": round(float(precision_score(
            y_true, y_pred, average="weighted", zero_division=0)) * 100, 2),
        "recall_weighted": round(float(recall_score(
            y_true, y_pred, average="weighted", zero_division=0)) * 100, 2),
        "f1_weighted": round(float(f1w) * 100, 2),
        "f1_weighted_ci95": [round(f1_lo * 100, 2), round(f1_hi * 100, 2)],
        "mcc": round(float(matthews_corrcoef(y_true, y_pred)), 4),
        "kappa": round(float(cohen_kappa_score(y_true, y_pred)), 4),
        "balanced_accuracy": round(float((rec_s[0] + rec_h[0]) / 2) * 100, 2),
        "cm": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
        "per_class": {
            "non_spam": {"precision": round(float(prec_h[0]) * 100, 2),
                         "recall": round(float(rec_h[0]) * 100, 2),
                         "f1": round(float(f1_h[0]) * 100, 2)},
            "spam": {"precision": round(float(prec_s[0]) * 100, 2),
                     "recall": round(float(rec_s[0]) * 100, 2),
                     "f1": round(float(f1_s[0]) * 100, 2)},
        },
    }
    if proba is not None:
        out["pr_auc"] = round(float(average_precision_score(y_true, proba)), 4)
    return out
