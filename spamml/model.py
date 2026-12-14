"""Training + threshold tuning dengan parameter eksplisit.

Fungsi-fungsi di sini sengaja menerima rentang threshold sebagai argumen
(temuan H-2: `_shared.find_best_threshold` memakai 0.10-0.95 untuk Metode 2
padahal script beku memakai 0.15-0.85).
"""
from __future__ import annotations

import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_selection import SelectKBest, chi2
from sklearn.metrics import f1_score
from sklearn.naive_bayes import ComplementNB
from xgboost import XGBClassifier


def find_threshold(proba, y_true, lo: float, hi: float, step: float = 0.01) -> tuple[float, float]:
    """Cari threshold yang memaksimalkan F1 weighted pada rentang [lo, hi)."""
    best_t, best_s = 0.5, -1.0
    for t in np.arange(lo, hi, step):
        pred = (proba >= t).astype(int)
        s = f1_score(y_true, pred, average="weighted", zero_division=0)
        if s > best_s:
            best_s, best_t = float(s), float(t)
    return best_t, best_s


def train_nb(X_word_tr, y_tr, sw_tr, feat):
    """ComplementNB di atas word TF-IDF + SelectKBest(chi2)."""
    k = min(feat.nb_k, X_word_tr.shape[1])
    selector = SelectKBest(chi2, k=k)
    X_sel = selector.fit_transform(X_word_tr, y_tr)
    model = ComplementNB(alpha=feat.nb_alpha)
    model.fit(X_sel, y_tr, sample_weight=sw_tr)
    return model, selector


def train_xgb(X_tr, y_tr, sw_tr, X_val, y_val, cfg, scale_pos_weight: float,
              device: str = "cuda"):
    model = XGBClassifier(
        n_estimators=cfg.n_estimators,
        learning_rate=cfg.learning_rate,
        max_depth=cfg.max_depth,
        scale_pos_weight=scale_pos_weight,
        subsample=cfg.subsample,
        colsample_bytree=cfg.colsample_bytree,
        gamma=cfg.gamma,
        reg_alpha=cfg.reg_alpha,
        reg_lambda=cfg.reg_lambda,
        min_child_weight=cfg.min_child_weight,
        random_state=cfg.random_state,
        eval_metric=cfg.eval_metric,
        tree_method=cfg.tree_method,
        device=device,
        early_stopping_rounds=cfg.early_stopping_rounds,
        n_jobs=1 if device == "cuda" else -1,
    )
    model.fit(X_tr, y_tr, sample_weight=sw_tr,
              eval_set=[(X_val, y_val)], verbose=False)
    return model


def full_matrix(word_mat, char_mat, extra_mat):
    return hstack([word_mat, char_mat, csr_matrix(extra_mat)]).astype(np.float32).tocsr()
