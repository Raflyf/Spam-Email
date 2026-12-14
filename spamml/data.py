"""Pemuatan data + pembersihan duplikat + split bebas kebocoran.

Semua fungsi hanya membaca CSV; tidak menulis apa pun.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")


def normalize_text(s: pd.Series) -> pd.Series:
    """Normalisasi untuk deteksi duplikat/grouping identitas dokumen.

    Agresif dengan sengaja: hanya huruf/angka yang dipertahankan, spasi
    dirapatkan. Dua email yang hanya beda spasi/punctuation/kapital dianggap
    dokumen yang sama.
    """
    t = s.fillna("").astype(str).str.lower()
    t = t.str.replace(r"[^a-z0-9]+", " ", regex=True).str.strip()
    return t


@dataclass
class Pool:
    frame: pd.DataFrame          # kolom: Text, Label, group
    n_raw: int
    n_unique: int
    per_class_raw: dict
    per_class_unique: dict

    def summary(self) -> dict:
        return {
            "n_raw": int(self.n_raw),
            "n_unique": int(self.n_unique),
            "duplicates_removed": int(self.n_raw - self.n_unique),
            "per_class_raw": {str(k): int(v) for k, v in self.per_class_raw.items()},
            "per_class_unique": {str(k): int(v) for k, v in self.per_class_unique.items()},
        }


def load_pool(csv_path: str | None = None, label_col: str = "Label",
              text_col: str = "Text", sep: str = ";") -> Pool:
    """Muat pool target lalu dedup berdasarkan teks ternormalisasi."""
    path = csv_path or os.path.join(DATA_DIR, "data_test_berlabel_awal.csv")
    df = pd.read_csv(path, sep=sep)
    if label_col not in df.columns:
        raise ValueError(f"kolom label {label_col!r} tidak ada di {path}")
    df = df.rename(columns={label_col: "Label", text_col: "Text"})
    df = df.dropna(subset=["Text", "Label"]).copy()
    df["Label"] = df["Label"].astype(int)
    df["group"] = normalize_text(df["Text"])
    df = df[df["group"].str.len() > 0]

    per_raw = df["Label"].value_counts().to_dict()
    # Satu label per grup; buang grup yang labelnya bertentangan (harus nol).
    conflicts = df.groupby("group")["Label"].nunique()
    bad = set(conflicts[conflicts > 1].index)
    if bad:
        df = df[~df["group"].isin(bad)]
    uniq = df.drop_duplicates("group").reset_index(drop=True)
    per_uniq = uniq["Label"].value_counts().to_dict()

    return Pool(
        frame=uniq[["Text", "Label", "group"]],
        n_raw=len(df) + int(df["group"].isin(bad).sum()),
        n_unique=len(uniq),
        per_class_raw=per_raw,
        per_class_unique=per_uniq,
    )


def balanced_sample(pool: Pool, n_per_class: int, seed: int = 42) -> pd.DataFrame:
    """Ambil n_per_class dokumen UNIK per kelas (dibatasi ketersediaan)."""
    rng = np.random.RandomState(seed)
    out = []
    for label in (0, 1):
        idx = pool.frame.index[pool.frame["Label"] == label].to_numpy()
        take = min(n_per_class, len(idx))
        out.append(pool.frame.loc[rng.choice(idx, size=take, replace=False)])
    return pd.concat(out).sample(frac=1.0, random_state=seed).reset_index(drop=True)


def group_split(df: pd.DataFrame, fractions: dict, seed: int = 42) -> dict:
    """Split berbasis grup (satu grup hanya di satu bagian).

    fractions: {"test": .70, "adapt": .15, "val": .15}
    Stratifikasi dilakukan per label dengan mengambil grup secara acak.
    """
    total = sum(fractions.values())
    if abs(total - 1.0) > 1e-9:
        raise ValueError(f"fraksi harus berjumlah 1.0, dapat {total}")
    rng = np.random.RandomState(seed)
    parts = {k: [] for k in fractions}
    for label in sorted(df["Label"].unique()):
        sub = df[df["Label"] == label]
        groups = sub["group"].drop_duplicates().to_numpy()
        rng.shuffle(groups)
        n = len(groups)
        # alokasi deterministik: sisa masuk ke bagian pertama (test)
        counts = {k: int(np.floor(n * f)) for k, f in fractions.items()}
        remainder = n - sum(counts.values())
        counts[list(fractions)[0]] += remainder
        start = 0
        for k in fractions:
            take = groups[start:start + counts[k]]
            start += counts[k]
            parts[k].append(sub[sub["group"].isin(take)])
    out = {}
    for k, frames in parts.items():
        out[k] = pd.concat(frames).sample(frac=1.0, random_state=seed).reset_index(drop=True)
    return out


def paraphrase_groups(df: pd.DataFrame, prefix_chars: int = 2000,
                      jaccard_threshold: float = 0.8,
                      max_shingles: int = 400) -> pd.Series:
    """Klaster near-duplicate berbasis shingle 5-kata + Jaccard + union-find.

    Dedup eksak tidak menangkap email yang hanya diedit sedikit (tambah salam,
    ganti nama, ubah satu tautan). Fungsi ini menggabungkan dokumen yang
    Jaccard shingle-nya >= ambang agar split tetap group-disjoint secara
    semantik, bukan hanya secara string.
    """
    texts = df["Text"].fillna("").astype(str).str.lower().str[:prefix_chars]

    def _sh(t: str) -> frozenset:
        words = re.findall(r"[a-z0-9]+", t)
        if len(words) < 5:
            return frozenset(words)
        all_sh = [" ".join(words[i:i + 5]) for i in range(len(words) - 4)]
        if len(all_sh) <= max_shingles:
            return frozenset(all_sh)
        # Sampling HARUS deterministik dan sama untuk semua dokumen, kalau tidak
        # Jaccard antar-dokumen tidak sebanding. Ambil kepala + ekor shingle.
        half = max_shingles // 2
        return frozenset(all_sh[:half] + all_sh[-half:])

    shingles = [_sh(t) for t in texts]
    n = len(df)
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    index: dict[str, list[int]] = {}
    for i, s in enumerate(shingles):
        candidates: set[int] = set()
        for token in s:
            bucket = index.get(token)
            if bucket:
                candidates.update(bucket[:40])
        for j in candidates:
            if find(i) == find(j):
                continue
            inter = len(s & shingles[j])
            union_len = len(s | shingles[j])
            if union_len and inter / union_len >= jaccard_threshold:
                union(i, j)
        for token in s:
            bucket = index.setdefault(token, [])
            if len(bucket) < 40:
                bucket.append(i)
    return pd.Series([f"nd{find(i)}" for i in range(n)], index=df.index, name="nd_group")


def merge_near_duplicates(df: pd.DataFrame, jaccard_threshold: float = 0.8) -> pd.DataFrame:
    """Ganti kolom `group` dengan klaster near-duplicate (exact + paraphrase).

    Klaster dihitung dari teks; teks identik otomatis bergabung karena
    Jaccard = 1.0, sehingga tidak perlu menggabungkan id unik per baris
    (menggabungkan id unik akan menghapus efek pengelompokan).
    """
    out = df.copy()
    out["group"] = paraphrase_groups(out, jaccard_threshold=jaccard_threshold).values
    return out
