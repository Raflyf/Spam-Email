"""Kunci angka audit v2: bukti di eval_results/v2/ tidak boleh bergeser diam-diam.

Test ini tidak melatih ulang apa pun; ia hanya membaca JSON hasil yang
di-commit. Jika seseorang mengubah protokol lalu menimpa JSON tanpa memperbarui
dokumen, test akan gagal.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2 = os.path.join(ROOT, "eval_results", "v2")


def _load(name):
    with open(os.path.join(V2, name), encoding="utf-8") as f:
        return json.load(f)


def test_ablation_ladder_numbers():
    runs = {r["config"]: r for r in _load("ablation.json")["runs"]}
    assert runs["F0_M1_persis"]["xgb"]["accuracy"] == 49.59
    assert runs["F1_plus_adaptasi"]["xgb"]["accuracy"] == 90.98
    assert runs["F2_plus_config_M2"]["xgb"]["accuracy"] == 87.70
    assert runs["F3_plus_val_target"]["xgb"]["accuracy"] == 92.01
    assert runs["F3_plus_val_target"]["nb"]["accuracy"] == 72.54


def test_adapt30_uses_thesis_proportion():
    d = _load("adapt30.json")
    assert d["protocol"]["adapt_weight"] == 8.0
    assert d["result"]["xgb"]["accuracy"] == 92.42


def test_strict_protocol_is_the_lower_bound():
    d = _load("strict.json")
    runs = {r["config"]: r for r in d["runs"]}
    s0, s3 = runs["S0_M1_persis"], runs["S3_best_v2"]
    assert s0["xgb"]["accuracy"] == 50.00
    assert s3["xgb"]["accuracy"] == 84.63
    assert s3["nb"]["accuracy"] == 75.37
    assert d["mcnemar_S0_vs_S3_xgb"]["p_value"] < 1e-20
    assert d["protocol"]["one_row_per_cluster"] is True
