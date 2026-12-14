"""Test paritas: membuktikan artefak & rumus cocok dengan angka skripsi.

Test ini TIDAK melatih ulang model; ia memuat artefak yang dikirim
(`web_app/saved_models/*.joblib`) dan memprediksi ulang test set beku.
Jika salah satu parameter berubah, confusion matrix akan bergeser dan
test gagal — tepat seperti yang diinginkan.
"""
import os
import sys

import joblib
import numpy as np
import pandas as pd
import pytest
from scipy.sparse import csr_matrix, hstack

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "web_app"))

from _shared import (  # noqa: E402
    THRESHOLD_RANGE_M1, THRESHOLD_RANGE_M2,
    extra_features_m1, extra_features_m2, preprocess,
)

DATA = os.path.join(ROOT, "data")
MODELS = os.path.join(ROOT, "web_app", "saved_models")
HAS_DATA = os.path.exists(os.path.join(DATA, "data_test_berlabel_awal.csv"))
HAS_M1 = os.path.exists(os.path.join(MODELS, "models_metode1.joblib"))
HAS_M2 = os.path.exists(os.path.join(MODELS, "models_metode2.joblib"))


def _frozen_test_frame():
    """Reproduksi persis sampling script skripsi (500/500, seed 42)."""
    df = pd.read_csv(os.path.join(DATA, "data_test_berlabel_awal.csv"), sep=";")
    df = df.rename(columns={"Label": "Spam/Ham"})
    ham = df[df["Spam/Ham"] == 0].sample(n=500, random_state=42)
    spam = df[df["Spam/Ham"] == 1].sample(n=500, random_state=42)
    return pd.concat([ham, spam]).sample(frac=1, random_state=42).reset_index(drop=True)


def _predict(model_path, extra_fn, frame):
    art = joblib.load(model_path)
    art["xgb_model"].set_params(device="cpu")
    texts = frame["Text"].apply(preprocess)
    extra = np.array([extra_fn(t) for t in frame["Text"]], dtype=np.float32)
    word = art["tfidf_word"].transform(texts)
    char = art["tfidf_char"].transform(texts)
    full = hstack([word, char, csr_matrix(extra)]).astype(np.float32).tocsr()
    p_xgb = art["xgb_model"].predict_proba(full)[:, 1]
    p_nb = art["nb_model"].predict_proba(art["selector"].transform(word))[:, 1]
    y = frame["Spam/Ham"].to_numpy(np.int32)
    return y, (p_nb >= art["thresh_nb"]).astype(int), (p_xgb >= art["thresh_xgb"]).astype(int)


def _cm(y, pred):
    fp = int(((y == 0) & (pred == 1)).sum())
    fn = int(((y == 1) & (pred == 0)).sum())
    tn = int(((y == 0) & (pred == 0)).sum())
    tp = int(((y == 1) & (pred == 1)).sum())
    return tn, fp, fn, tp


@pytest.mark.skipif(not (HAS_DATA and HAS_M2),
                    reason="data atau artefak model M2 tidak tersedia")
def test_metode2_reproduces_published_confusion_matrix():
    """NB 204/146/15/335 dan XGB 333/17/32/318 (eval_results/NB_XGB_MIX_IMPROVED.csv)."""
    from sklearn.model_selection import train_test_split

    frame = _frozen_test_frame()
    _, test = train_test_split(frame, train_size=0.3, random_state=42,
                               stratify=frame["Spam/Ham"])
    test = test.reset_index(drop=True)

    y, nb_pred, xgb_pred = _predict(
        os.path.join(MODELS, "models_metode2.joblib"), extra_features_m2, test)
    assert _cm(y, nb_pred) == (204, 146, 15, 335)
    assert _cm(y, xgb_pred) == (333, 17, 32, 318)
    assert round((y == xgb_pred).mean() * 100, 2) == 93.00


@pytest.mark.skipif(not (HAS_DATA and HAS_M1),
                    reason="data atau artefak model M1 tidak tersedia")
def test_metode1_reproduces_published_confusion_matrix():
    """NB 67/433/52/448 dan XGB 201/299/219/281 (eval_results/NB_XGB_PURE.csv)."""
    frame = _frozen_test_frame()
    y, nb_pred, xgb_pred = _predict(
        os.path.join(MODELS, "models_metode1.joblib"), extra_features_m1, frame)
    assert _cm(y, nb_pred) == (67, 433, 52, 448)
    assert _cm(y, xgb_pred) == (201, 299, 219, 281)


def test_threshold_ranges_match_frozen_scripts():
    """M1 0.10-0.95 (PURE:265), M2 0.15-0.85 (MIX:236)."""
    assert THRESHOLD_RANGE_M1 == (0.10, 0.95)
    assert THRESHOLD_RANGE_M2 == (0.15, 0.85)
