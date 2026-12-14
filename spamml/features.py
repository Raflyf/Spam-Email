"""Fitur v2 — satu sumber kebenaran yang sama dengan webapp.

Modul ini sengaja mendelegasikan preprocessing/fitur ke `web_app/_shared.py`
agar mode riset dan mode produksi tidak bisa drift lagi (temuan H-2 audit).
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.join(_ROOT, "web_app") not in sys.path:
    sys.path.insert(0, os.path.join(_ROOT, "web_app"))

from _shared import (  # noqa: E402  (path manipulation di atas)
    HAM_PLATFORMS,
    preprocess,
    extra_features_m1,
    extra_features_m2,
)

__all__ = [
    "HAM_PLATFORMS", "preprocess", "extra_features_m1", "extra_features_m2",
    "extra_matrix", "build_tfidf",
]


def extra_matrix(texts, method: str = "m2") -> np.ndarray:
    fn = extra_features_m1 if method == "m1" else extra_features_m2
    return np.array([fn(t) for t in texts], dtype=np.float32)


def build_tfidf(train_texts, other_texts: dict, feat_config):
    """Fit TF-IDF hanya pada teks latih, transform bagian lain.

    Mengembalikan (word, char, {name: (word_mat, char_mat)}) sebagai sparse.
    """
    from sklearn.feature_extraction.text import TfidfVectorizer

    word = TfidfVectorizer(
        max_features=feat_config.word_max_features, ngram_range=(1, 2),
        min_df=2, max_df=0.85, stop_words="english", sublinear_tf=True,
    )
    char = TfidfVectorizer(
        max_features=feat_config.char_max_features, analyzer="char_wb",
        ngram_range=(3, 5), min_df=feat_config.char_min_df,
        max_df=0.90, sublinear_tf=True,
    )
    Xw = word.fit_transform(train_texts)
    Xc = char.fit_transform(train_texts)
    out = {name: (word.transform(texts), char.transform(texts))
           for name, texts in other_texts.items()}
    return word, char, (Xw, Xc), out
