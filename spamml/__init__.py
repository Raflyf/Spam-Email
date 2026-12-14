"""spamml — pipeline v2 untuk audit ulang skripsi spam email.

Prinsip:
- Tidak mengubah script beku (ml_scripts/), data/, grafik, atau model terbit.
- Konfigurasi v1 dikunci sebagai dataclass beku agar bisa direproduksi.
- Protokol evaluasi v2: dedup teks -> split group-disjoint -> threshold dari
  validasi domain target -> laporan dengan CI bootstrap + McNemar.
"""
from .config import XGBConfig, FeatConfig, M1_XGB, M2_XGB, M1_FEAT, M2_FEAT, THRESH_M1, THRESH_M2
from . import data, features, metrics, model

__all__ = [
    "XGBConfig", "FeatConfig", "M1_XGB", "M2_XGB", "M1_FEAT", "M2_FEAT",
    "THRESH_M1", "THRESH_M2", "data", "features", "metrics", "model",
]
