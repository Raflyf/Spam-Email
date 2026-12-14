"""Test integritas data: duplikat, kebocoran, dan validasi label.

Angka di sini adalah temuan audit 2026-12-14; test menjaga agar regresi
protokol (mis. dedup yang hilang) langsung terlihat.
"""
import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "web_app"))

from spamml import data as D  # noqa: E402


@pytest.fixture(scope="module")
def pool():
    # Dataset email pribadi sengaja tidak di-commit (lihat .gitignore).
    # Di CI tanpa data, test yang butuh pool harus di-skip, bukan gagal.
    for name in ("emails.csv", "data_test_berlabel_awal.csv"):
        if not os.path.exists(os.path.join(ROOT, "data", name)):
            pytest.skip(f"data/{name} tidak tersedia (repo publik)")
    return D.load_pool()


def test_pool_has_405_duplicate_rows(pool):
    """2.500 baris -> 2.095 teks unik (normalisasi)."""
    assert pool.n_raw == 2500
    assert pool.n_unique == 2095
    assert pool.n_raw - pool.n_unique == 405


def test_ham_unique_is_below_claimed_500(pool):
    """Klaim '500 non-spam' tidak mungkin: hanya 348 teks ham unik."""
    assert pool.per_class_unique[0] == 348
    assert pool.per_class_unique[1] == 1747


def test_group_split_is_disjoint(pool):
    df = D.balanced_sample(pool, n_per_class=348, seed=42)
    parts = D.group_split(df, {"test": 0.70, "adapt": 0.15, "val": 0.15}, seed=42)
    sets = {k: set(v["group"]) for k, v in parts.items()}
    assert not (sets["test"] & sets["adapt"])
    assert not (sets["test"] & sets["val"])
    assert not (sets["adapt"] & sets["val"])


def test_normalize_labels_rejects_multiclass():
    from evaluator import normalize_labels

    s = pd.Series([-1, 0, 1, 1])
    with pytest.raises(ValueError):
        normalize_labels(s)


def test_normalize_labels_accepts_binary_strings():
    from evaluator import normalize_labels

    out = normalize_labels(pd.Series(["spam", "ham", "Ham", "SPAM"]))
    assert out.tolist() == [1, 0, 0, 1]


def test_find_best_threshold_respects_bounds():
    from _shared import find_best_threshold

    proba = np.array([0.05, 0.2, 0.5, 0.8, 0.99])
    y = np.array([0, 1, 1, 1, 0])
    t, _ = find_best_threshold(proba, y, 0.15, 0.85)
    assert 0.15 <= t < 0.85
    t2, _ = find_best_threshold(proba, y, 0.10, 0.95)
    assert 0.10 <= t2 < 0.95


def test_near_duplicate_clustering_reduces_groups(pool):
    """Paraphrase dekat harus bergabung: jumlah klaster < jumlah teks unik."""
    df = D.balanced_sample(pool, n_per_class=348, seed=42)
    merged = D.merge_near_duplicates(df, jaccard_threshold=0.8)
    assert merged["group"].nunique() < len(merged)


def test_near_duplicate_split_has_no_cross_leak(pool):
    """Setelah klaster near-duplicate, tidak ada klaster di dua bagian."""
    df = D.balanced_sample(pool, n_per_class=348, seed=42)
    merged = D.merge_near_duplicates(df, jaccard_threshold=0.8)
    reps = merged.groupby("group", sort=False).first().reset_index()
    parts = D.group_split(reps, {"test": 0.70, "adapt": 0.15, "val": 0.15}, seed=42)
    assert not (set(parts["test"]["group"]) & set(parts["adapt"]["group"]))
    assert not (set(parts["test"]["group"]) & set(parts["val"]["group"]))
    assert not (set(parts["adapt"]["group"]) & set(parts["val"]["group"]))
