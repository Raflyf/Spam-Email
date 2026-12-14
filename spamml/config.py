"""Konfigurasi beku v1 + konfigurasi v2.

Nilai v1 disalin dari script skripsi yang dibekukan:
  NB_XGB_PURE.py      -> M1_*
  NB_XGB_MIX_IMPROVED.py -> M2_*
Jangan ubah nilai v1; ia dipakai untuk membuktikan paritas reproduksi.
"""
from dataclasses import dataclass, field
from typing import Tuple


@dataclass(frozen=True)
class XGBConfig:
    n_estimators: int
    learning_rate: float
    max_depth: int
    subsample: float
    colsample_bytree: float
    gamma: float
    reg_alpha: float
    reg_lambda: float
    min_child_weight: int
    early_stopping_rounds: int
    tree_method: str = "hist"
    eval_metric: str = "logloss"
    random_state: int = 42


# NB_XGB_PURE.py:233-250
M1_XGB = XGBConfig(
    n_estimators=2000, learning_rate=0.03, max_depth=7, subsample=0.8,
    colsample_bytree=0.7, gamma=0.3, reg_alpha=0.05, reg_lambda=1.0,
    min_child_weight=3, early_stopping_rounds=60,
)

# NB_XGB_MIX_IMPROVED.py:261-278
M2_XGB = XGBConfig(
    n_estimators=3000, learning_rate=0.02, max_depth=6, subsample=0.75,
    colsample_bytree=0.6, gamma=0.5, reg_alpha=0.1, reg_lambda=2.0,
    min_child_weight=5, early_stopping_rounds=80,
)


@dataclass(frozen=True)
class FeatConfig:
    word_max_features: int
    char_max_features: int
    char_min_df: int
    nb_alpha: float
    nb_k: int
    spam_keywords: Tuple[str, ...]
    name: str = ""


_KW_M1 = (
    "free", "click", "unsubscribe", "offer", "winner", "won",
    "urgent", "immediately", "guarantee", "bonus", "prize", "cash",
    "congratulations", "selected", "limited", "exclusive", "deal",
    "discount", "save", "earn", "income", "money", "profit",
    "investment", "million", "percent", "verify", "account",
    "password", "security", "bank", "credit", "loan",
    "pharmacy", "pills", "medication", "weight", "diet",
    "buy now", "order now", "act now", "click here",
    "this is not spam", "you have been selected",
)

_KW_M2 = (
    "free", "click", "unsubscribe", "offer", "winner", "won",
    "urgent", "immediately", "guarantee", "bonus", "prize", "cash",
    "congratulations", "selected", "limited", "exclusive", "deal",
    "discount", "save", "earn", "income", "money", "profit",
    "investment", "million", "percent", "risk", "verify",
    "account", "password", "bank", "credit", "loan",
    "pharmacy", "pills", "medication", "weight", "diet",
)

# NB_XGB_PURE.py:168-186 + :218-226
M1_FEAT = FeatConfig(
    word_max_features=20000, char_max_features=10000, char_min_df=2,
    nb_alpha=0.05, nb_k=12000, spam_keywords=_KW_M1, name="M1",
)

# NB_XGB_MIX_IMPROVED.py:192-203 + :245-250
M2_FEAT = FeatConfig(
    word_max_features=20000, char_max_features=8000, char_min_df=3,
    nb_alpha=0.1, nb_k=12000, spam_keywords=_KW_M2, name="M2",
)

# Rentang pencarian threshold yang benar-benar dipakai tiap script beku.
THRESH_M1 = (0.10, 0.95)
THRESH_M2 = (0.15, 0.85)

# Konstanta protokol
ADAPT_WEIGHT_V1 = 8.0
SEED_V1 = 42
