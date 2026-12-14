# Dokumentasi Model Klasifikasi Spam Email (Skripsi)

## 1. Judul Skripsi

> **"Analisis Performa Complement Naive Bayes dan XGBoost dalam Mengatasi Concept Drift pada Klasifikasi Spam Email Menggunakan Pendekatan Domain Adaptation"**

**Catatan terminologi:** Concept Drift yang dimaksud adalah **Covariate Shift** — pergeseran distribusi statistik data akibat perbedaan era antara data training (email Kaggle 2000-an) dan data uji (email pribadi modern). Ini diterima secara akademis dalam literatur spam filtering.

---

## 2. Konteks & Tujuan Skripsi

Skripsi membandingkan **2 metode** klasifikasi spam email menggunakan **Naive Bayes (ComplementNB)** dan **XGBoost**:

| Metode       | Deskripsi                                                                                        | File Skrip               |
| ------------ | ------------------------------------------------------------------------------------------------ | ------------------------ |
| **Metode 1** | Train murni di `emails.csv` (Kaggle, era 2000-an), test di email pribadi modern — tanpa adaptasi | `NB_XGB_PURE.py`         |
| **Metode 2** | Sama + domain adaptation: 30% data test dimasukkan ke training dengan instance weighting 8×      | `NB_XGB_MIX_IMPROVED.py` |

**Hipotesis:** H1 — Domain Adaptation meningkatkan performa secara signifikan karena mengatasi domain gap antara data historis dan email modern.

---

## 3. Hasil Evaluasi Final (Mode Full, identik skrip skripsi)

Sumber angka: `eval_results/NB_XGB_PURE.csv` dan `eval_results/NB_XGB_MIX_IMPROVED.csv`.
Nilai di bawah adalah **nilai beku** yang tertulis di skripsi; jangan diubah.
Lihat `docs/AUDIT_V2_2026-12-14.md` untuk catatan validitas (duplikat adaptasi,
konfounding M1 vs M2) dan `docs/AUDIT_PENUH_2026-12-14.md` untuk audit lengkap.

### Metode 1 — Tanpa Domain Adaptation

| Model       | Akurasi | Presisi | Recall | F1-Score | Threshold |
| ----------- | ------- | ------- | ------ | -------- | --------- |
| Naive Bayes | 51.50%  | 53.58%  | 51.50% | 43.26%   | 0.42      |
| XGBoost     | 48.20%  | 48.15%  | 48.20% | 47.87%   | 0.73      |

### Metode 2 — Domain Adaptation 30% (Final)

| Model       | Akurasi | Presisi | Recall | F1-Score | Threshold |
| ----------- | ------- | ------- | ------ | -------- | --------- |
| Naive Bayes | **77.00%** | 81.40% | 77.00% | 76.17% | 0.51  |
| XGBoost     | **93.00%** | 93.08% | 93.00% | 93.00% | 0.64  |

**Confusion Matrix XGBoost (Metode 2):** TN=333, FP=17, FN=32, TP=318
**Config:** Train=5.728 email | Adapt=300 (30%) | Test=700 | GPU CUDA RTX 3050

**Eksperimen Rasio Adaptasi (dari `eval_results/NB_XGB_ADAPT_RATIO_EXPERIMENT.csv`):**

- 10% → XGB M2: 83.00%
- 20% → XGB M2: 91.38%
- 30% → XGB M2: **93.00%** (dipakai di skripsi)
- 40% → XGB M2: 93.50%

Catatan: angka 50% pernah tercatat di `experiment_history.json` web app, tetapi
tidak ada di CSV eksperimen resmi; jangan dikutip tanpa rerun. Keempat rasio
memakai ukuran test berbeda (900/800/700/600), sehingga trennya tidak
sebanding langsung.

### Koreksi v2 (hasil uji langsung, 14 Des 2026)

Angka di atas tetap sah sebagai **hasil run skripsi**, tetapi bukan estimasi
generalisasi yang bersih. Uji ulang pada test yang di-dedup dan group-disjoint
(`experiments/run_v2_ablation.py`, `eval_results/v2/ablation.json`):

| Konfigurasi | CNB | XGB |
|---|---|---|
| Metode 1 persis (test bersih) | 56,56% | 49,59% |
| + adaptasi 15% bobot 8x | 58,40% | 90,98% |
| + paket konfigurasi M2 | 58,61% | 87,70% |
| + threshold dari validasi target | **72,54%** | **92,01%** |

Uji paling ketat (klaster near-duplicate, satu wakil per klaster, test bebas
paraphrase, n=410): Metode 1 XGB 50,00%, konfigurasi terbaik 84,63%
(CI 80,82–87,80; McNemar p=8,2e-29), CNB 75,37%. Jadi rentang estimasi yang
bisa dipertanggungjawabkan adalah **84,63%–92,01%**, bukan 93,00%.

Bukti kunci: 112 dari 700 baris test Metode 2 adalah salinan persis data
adaptasi; pada baris itu akurasi 100,00%, pada 588 baris bersih 91,67%.
Recall spam pada 625 spam yang belum pernah dipakai model = 91,2% (M2) vs
55,6% (M1), sehingga efek adaptasi tetap nyata. Rincian: `docs/AUDIT_V2_2026-12-14.md`.

---

## 4. Dataset

| File                          | Keterangan                                   | Jumlah       |
| ----------------------------- | -------------------------------------------- | ------------ |
| `data/emails.csv`             | Dataset training utama (Kaggle, era 2000-an) | 5.728 email  |
| `data/data_test_berlabel_awal.csv` | Dataset test email pribadi (sep=`;`)     | 2.500 baris / 2.095 teks unik |
| `data/enron_spam_data.csv`    | Dataset tambahan (tidak dipakai di final)    | 33.716 email |
| `DATA/DATA EMAIL/data_test_pribadi.csv` | Sumber mentah HTML (di luar repo)   | 10.705 baris, label kosong |

**Balancing test set:** 500 Non-Spam + 500 Spam = 1.000 email. Penting: hanya
ada **348 teks non-spam unik** di pool, sehingga 152 baris "non-spam" adalah
duplikat. Klaim 500 email non-spam yang berbeda tidak didukung data.
**Label kolom:** `emails.csv` → `text`, `spam` (0/1) | `data_test_berlabel_awal.csv` → `Text`, `Label` (0/1, sep=`;`)

---

## 5. Pipeline ML (Identik Kedua Skrip)

> Catatan audit: klaim "identik" hanya benar untuk **Metode 1**. Metode 2 tidak
> identik dengan Metode 1 — ia mengubah hyperparameter XGB, alpha NB, bobot NB,
> fitur char, daftar keyword, dan rentang threshold sekaligus. Lihat
> `docs/AUDIT_V2_2026-12-14.md` §5.

### Preprocessing

```
lowercase → urltoken → emailtoken → pricetoken → longnum → numtoken → bersihkan simbol
```

### Fitur Lengkap

**A. TF-IDF**

- Word: unigram+bigram, max_features=20.000, min_df=2, max_df=0.85, sublinear_tf=True
- Char: char_wb, ngram(3,5), max_features=8.000, min_df=3, max_df=0.90
  (khusus Metode 2; Metode 1 memakai 10.000 / min_df=2)

**B. Fitur Struktural (13 fitur)**

1. Panjang email normalized (min(length/3000, 1.0))
2. Kepadatan tanda seru (excl/length)
3. Kepadatan simbol dollar ($/length)
4. Kepadatan tanda tanya (?/length)
5. Rasio huruf kapital (upper/length)
6. Rasio kata ALL-CAPS (all_caps/n_words)
7. URL density (min(url/5, 1.0))
8. Email address density (email_count/n_words)
9. HTML tag density (min(tags/20, 1.0))
10. Banyak tanda seru binary (>3)
11. Terlalu banyak kapital binary (>30%)
12. Panjang dalam kata normalized (min(n_words/500, 1.0))
13. Deteksi platform legitimate binary (Facebook, Google, GitHub, dll)

**C. Keyword Spam (35 fitur binary, khusus Metode 2)**
urgent, immediately, free, offer, winner, won, guarantee, bonus, prize, cash,
congratulations, selected, limited, exclusive, deal, discount, save, earn, income,
money, profit, investment, million, percent, risk, verify, account, password, bank,
credit, loan, pharmacy, pills, medication, weight, diet, click, unsubscribe

Metode 1 memakai 44 entri (termasuk frasa `buy now`, `order now`, `act now`,
`click here`, `this is not spam`, `you have been selected`); Metode 2 membuang
frasa dan menambah `risk`. Karena itu total fitur berbeda (lihat di bawah).

**D. SelectKBest Chi-Square (untuk NB saja)**

- k=12.000 (pilih 12.000 fitur terbaik dari 20.000 word TF-IDF)

**Total fitur:**

- NB: 12.000 (setelah SelectKBest)
- XGB Metode 2: 28.051 (20k word + 8k char + 51 struktural/keyword)
- XGB Metode 1: 30.057 (20k word + 10k char + 57 struktural/keyword)

**Catatan fitur HTML:** kedua dataset beku tidak mengandung satu tag HTML pun
(0/5.728 dan 0/2.500), sehingga fitur `html_tags` konstan nol saat training.
Fitur itu hanya bisa menyala untuk input HTML mentah di web app, di luar
distribusi training. Pertimbangkan membuangnya atau melatih pada data ber-HTML.

### Hyperparameter XGBoost Metode 2

```python
n_estimators=3000, learning_rate=0.02, max_depth=6,
scale_pos_weight=ratio, subsample=0.75, colsample_bytree=0.6,
gamma=0.5, reg_alpha=0.1, reg_lambda=2.0, min_child_weight=5,
tree_method='hist', device='cuda', early_stopping_rounds=80
```

### Hyperparameter XGBoost Metode 1

```python
n_estimators=2000, learning_rate=0.03, max_depth=7,
scale_pos_weight=ratio, subsample=0.8, colsample_bytree=0.7,
gamma=0.3, reg_alpha=0.05, reg_lambda=1.0, min_child_weight=3,
tree_method='hist', device='cuda', early_stopping_rounds=60
```

### Rentang threshold dinamis

- Metode 1: 0,10–0,95 (`NB_XGB_PURE.py:265`)
- Metode 2: 0,15–0,85 (`NB_XGB_MIX_IMPROVED.py:236`)

Web app kini memakai konstanta `THRESHOLD_RANGE_M1` / `THRESHOLD_RANGE_M2` di
`web_app/_shared.py` agar tidak drift lagi.

---

## 6. Visualisasi yang Dihasilkan Skrip Skripsi

### Metode 1 (NB_XGB_PURE.py) — 4 Gambar

1. `Gambar_IV_ConfusionMatrix_NB_Metode1.png` — heatmap biru, DPI 300
2. `Gambar_IV_ConfusionMatrix_XGB_Metode1.png` — heatmap hijau
3. `Gambar_IV_Top20_ChiSquare_Metode1.png` — bar chart horizontal
4. `Gambar_IV_Perbandingan_Metrik_Metode1.png` — NB vs XGB

### Metode 2 (NB_XGB_MIX_IMPROVED.py) — 5 Gambar

1. `Gambar_IV_ConfusionMatrix_NB_Metode2.png`
2. `Gambar_IV_ConfusionMatrix_XGB_Metode2.png`
3. `Gambar_IV_Top20_ChiSquare_Metode2.png`
4. `Gambar_IV_Perbandingan_Metrik_Metode2.png`
5. `Gambar_IV_Perbandingan_Metode1_vs_Metode2.png` ← TERPENTING untuk skripsi

---

## 7. Narasi Siap Pakai untuk BAB 4

**Metode 1 (rendah):**

> "Hasil pengujian Metode 1 menunjukkan akurasi Naive Bayes sebesar 51,50% dan XGBoost sebesar 48,00%. Rendahnya akurasi ini disebabkan oleh domain gap yang signifikan antara dataset pelatihan (email Kaggle era 2000-an) dan data uji (email pribadi modern). Hal ini membuktikan bahwa model yang dilatih pada data historis tidak dapat langsung diterapkan pada email kontemporer tanpa adaptasi."

**Metode 2 (tinggi):**

> "Dengan menerapkan domain adaptation menggunakan 30% data uji sebagai data adaptasi dengan instance weighting 8×, akurasi meningkat drastis: Naive Bayes menjadi 77% dan XGBoost mencapai 93%. Peningkatan sebesar +44,00% pada XGBoost membuktikan efektivitas domain adaptation dalam mengatasi domain gap."

**Perbandingan:**

> "XGBoost dengan domain adaptation berhasil mendeteksi 318 dari 350 email spam (recall 90,86%) dengan hanya 17 false positive, menjadikannya model yang handal untuk implementasi nyata."

**Confusion Matrix XGBoost Metode 2:**

- TN=333 (Non-Spam benar terdeteksi)
- FP=17 (Non-Spam salah dianggap Spam — merugikan user)
- FN=32 (Spam lolos — bahaya keamanan)
- TP=318 (Spam benar terdeteksi)

---

## 8. Cara Menjalankan Skrip Skripsi (bukan web app)

```cmd
cd D:\skripsi\skripsi_spam\Code_Spam_Email

# Metode 1
.venv\Scripts\python.exe NB_XGB_PURE.py

# Metode 2
.venv\Scripts\python.exe NB_XGB_MIX_IMPROVED.py
```

Output: file CSV hasil + 4/5 file PNG grafik.

---

## 9. Struktur File Proyek (Model)

`
Code_Spam_Email/
├── NB_XGB_PURE.py              ← Metode 1 FINAL (tidak diubah)
├── NB_XGB_MIX_IMPROVED.py      ← Metode 2 FINAL
├── NB_XGB_ADAPT_RATIO_EXPERIMENT.py ← Skrip uji rasio adaptasi
├── DOKUMENTASI_MODEL.md        ← File ini
├── data/                       ← Folder seluruh dataset
├── eval_results/               ← Hasil eksekusi model (CSV logs)
└── grafik_skripsi/             ← Kumpulan file output visual / grafik (.png)
`

