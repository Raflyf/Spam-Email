# Dokumentasi Lengkap — Skripsi & Web App Spam Email Classifier

**Mahasiswa:** Rafly Firmansyah
**Program Studi:** Informatika, Universitas Bina Sarana Informatika
**Tanggal terakhir update:** 30 Juni 2026
**Direktori proyek:** `D:\skripsi\skripsi_spam\Code_Spam_Email`

---

## 🆕 Recent Updates (30 Juni 2026) — Phase 1, 2, 3 Implementation

### Phase 1: Backend Refactoring & Code Quality

**Tujuan:** Menghilangkan duplikasi kode, meningkatkan maintainability, dan memperbaiki struktur backend.

#### 1.1 Modul Bersama [`_shared.py`](web_app/_shared.py)

**Masalah Awal:**

- Duplikasi kode preprocessing dan feature engineering di [`evaluator.py`](web_app/evaluator.py) (242 baris) dan [`model_pipeline.py`](web_app/model_pipeline.py) (185 baris)
- Total ~427 baris kode duplikat yang sulit dipelihara
- Perubahan harus dilakukan di 2 tempat berbeda, risiko inkonsistensi tinggi

**Solusi:**

- Ekstraksi fungsi bersama ke modul baru [`web_app/_shared.py`](web_app/_shared.py) (187 baris)
- **Konten modul:**
  - Constants: `SPAM_KW_M1` (44 kata kunci) & `SPAM_KW_M2` (38 kata kunci), `HAM_PLATFORMS` (20 platform legitimate)
  - Preprocessing: `preprocess()` — lowercase, tokenisasi URL/email/harga/angka
  - Feature Engineering: `build_features()` — 13 fitur struktural + 35 fitur keyword binary
  - Utilities: `find_optimal_threshold()` — pencarian threshold optimal via F1-score maximization

**Dampak:**

- ✅ **Reduksi duplikasi:** -427 baris → +187 baris = **hemat 240 baris (~56%)**
- ✅ **Single source of truth:** Perubahan di `_shared.py` otomatis berlaku di semua pipeline
- ✅ **Maintainability:** Lebih mudah debug dan test karena logika terpusat
- ✅ **Konsistensi:** Preprocessing Mode Teks & Mode CSV dijamin identik

**File yang Direfactor:**

- [`web_app/evaluator.py`](web_app/evaluator.py) — import dari `_shared` (lines 12-15)
- [`web_app/model_pipeline.py`](web_app/model_pipeline.py) — import dari `_shared` (lines 10-13)

---

#### 1.2 Perbaikan Critical Backend Issues

| #   | Issue                        | File                                   | Solusi                                                                                      |
| --- | ---------------------------- | -------------------------------------- | ------------------------------------------------------------------------------------------- |
| 1   | **Zombie job cleanup**       | [`app.py`](web_app/app.py)             | Cleanup otomatis saat server boot — worker terputus ditandai error di `result.json`         |
| 2   | **Memory leak prevention**   | [`app.py`](web_app/app.py)             | `del jobs[job_id]` setelah worker selesai, RAM tidak membengkak                             |
| 3   | **Fallback job status sync** | [`app.py`](web_app/app.py)             | Force-write `result.json` sinkron jika worker cancelled/failed                              |
| 4   | **VRAM optimization**        | [`evaluator.py`](web_app/evaluator.py) | `max_bin=128` untuk dataset >10K baris (sebelumnya 64, dinaikkan untuk rasionalitas sidang) |

---

### Phase 2: Frontend Architecture & Accessibility

**Tujuan:** Modularisasi frontend, meningkatkan performa, dan memperbaiki accessibility critical issues.

#### 2.1 Pemecahan Monolitik JavaScript

**Masalah Awal:**

- File `script.js` monolitik: **2.400+ baris** dalam 1 file
- Sulit dipelihara, scroll panjang untuk mencari fungsi
- Tidak ada separation of concerns

**Solusi:** Pemisahan menjadi 4 modul mandiri:

| File                                             | Lines | Tanggung Jawab                                                                    |
| ------------------------------------------------ | ----- | --------------------------------------------------------------------------------- |
| [`utils.js`](web_app/static/js/utils.js)         | ~400  | Fungsi bantuan global, UI utilities, dark mode, toast notifications               |
| [`mode_text.js`](web_app/static/js/mode_text.js) | ~600  | Logika Mode Teks: prediksi single/batch, highlight spam keywords, copy results    |
| [`mode_csv.js`](web_app/static/js/mode_csv.js)   | ~800  | Logika Mode CSV: upload, evaluasi, polling, Chart.js rendering, Top 20 Chi-Square |
| [`history.js`](web_app/static/js/history.js)     | ~600  | Sistem Riwayat: sortable table, search/filter, comparison modal, pin/unpin        |

**Strategi Pemuatan:**

- Sequential loading di [`index.html`](web_app/templates/index.html) (lines 1043-1046)
- Global variable scope tetap utuh untuk backward compatibility
- Tidak menggunakan ES6 modules karena kompleksitas legacy code

**Dampak:**

- ✅ **Maintainability:** Setiap developer bisa fokus di 1 concern
- ✅ **Debuggability:** Console errors langsung point ke file spesifik
- ✅ **Performance:** Browser bisa parallel-download 4 file kecil vs 1 file besar
- ✅ **Code organization:** Fungsi mudah ditemukan berdasarkan kategori

---

#### 2.2 Accessibility Improvements

**Berdasarkan audit WCAG 2.2 di [`UI_UX_AUDIT_REPORT.md`](UI_UX_AUDIT_REPORT.md):**

| #   | Issue                              | Priority    | Solusi                                                                                    | File                                         |
| --- | ---------------------------------- | ----------- | ----------------------------------------------------------------------------------------- | -------------------------------------------- |
| 1   | **Missing reduced motion support** | P0 Critical | `@media (prefers-reduced-motion: reduce)` — disable semua animasi                         | [`style.css`](web_app/static/style.css:2003) |
| 2   | **Sortable table keyboard nav**    | P1 High     | Header tabel Riwayat kini clickable dengan keyboard (`tabindex="0"`, Enter/Space handler) | [`history.js`](web_app/static/js/history.js) |
| 3   | **Tooltip instant feedback**       | P1 High     | Tooltip nama eksperimen muncul instant (<50ms) via JS `position:fixed`                    | [`history.js`](web_app/static/js/history.js) |
| 4   | **Focus visible states**           | P1 High     | Semua interactive elements punya `:focus-visible` outline                                 | [`style.css`](web_app/static/style.css)      |
| 5   | **Color contrast**                 | P2 Medium   | Badge NON-SPAM/SPAM disesuaikan kontras untuk dark mode                                   | [`style.css`](web_app/static/style.css)      |

---

#### 2.3 Animation & Performance Fixes

**Critical Performance Issues (P0):**

| Issue                      | Before                                    | After                                                   | Impact                                           |
| -------------------------- | ----------------------------------------- | ------------------------------------------------------- | ------------------------------------------------ |
| **Layout thrashing**       | `transition: width 0.5s`                  | `transition: transform 0.5s` + `scaleX()`               | 60fps stabil, no jank                            |
| **Bounce easing**          | `cubic-bezier(0.175, 0.885, 0.32, 1.275)` | `cubic-bezier(0.25, 0.46, 0.45, 0.94)` (ease-out-quart) | Motion konsisten dengan brand "Academic Premium" |
| **Memory leak prevention** | N/A                                       | `beforeunload` event cleanup Chart.js & polling timers  | Prevent RAM bloat di long sessions               |

---

### Phase 3: New Features & UI/UX Polish

**Tujuan:** Menambahkan 5 fitur baru yang diminta user, memperbaiki responsivitas mobile, dan polish final pre-sidang.

#### 3.1 Five New Features

##### 1. **Sortable Batch Evaluation Table**

- **Lokasi:** Tab Riwayat (history table)
- **Fitur:** Klik header kolom untuk sort ascending/descending
- **Indikator:** ▲ (asc) / ▼ (desc) / ⇅ (default)
- **Kolom sortable:** No, Waktu, NB M1, XGB M1, NB M2, XGB M2, Waktu(s)
- **File:** [`history.js`](web_app/static/js/history.js) — `handleHeaderClick()`

##### 2. **Quick Preset Selector (Mode CSV)**

- **Lokasi:** Mode CSV, bagian atas form
- **Preset:** Fast (1-2 menit) vs Full (10-30 menit, identik skrip skripsi)
- **Parameter otomatis:**
  - Fast: 10K word features, 500 XGB trees
  - Full: 20K word features, 3000 XGB trees
- **File:** [`index.html`](web_app/templates/index.html:412-426), [`mode_csv.js`](web_app/static/js/mode_csv.js)

##### 3. **Tooltips for Table Headers**

- **Lokasi:** Tab Riwayat, hover header kolom
- **Konten:** Penjelasan singkat tiap kolom (misal: "NB M1: Akurasi Naive Bayes Metode 1")
- **Teknologi:** JS tooltip `position:fixed` (tidak terpotong overflow)
- **File:** [`history.js`](web_app/static/js/history.js) — `createColumnTooltips()`

##### 4. **CSV Preview Before Training**

- **Lokasi:** Mode CSV, setelah upload CSV
- **Info ditampilkan:** Total rows, Non-Spam count, Spam count, kolom terdeteksi, rata-rata panjang teks
- **Endpoint:** `POST /dataset_preview`
- **File:** [`app.py`](web_app/app.py:158-180), [`mode_csv.js`](web_app/static/js/mode_csv.js)

##### 5. **Visual Sort Indicators**

- **Lokasi:** Tab Riwayat, header tabel
- **Indikator:** ⇅ (unsorted) → ▲ (ascending) → ▼ (descending)
- **State management:** `_sortState` global variable
- **File:** [`history.js`](web_app/static/js/history.js)

---

#### 3.2 Critical Bug Fixes

| #   | Bug                                       | Severity | Root Cause                                       | Solusi                                             | File                                         |
| --- | ----------------------------------------- | -------- | ------------------------------------------------ | -------------------------------------------------- | -------------------------------------------- |
| 1   | **Confusion Matrix angka kecil di HP**    | P0       | Font 13px terlalu kecil untuk metrik krusial     | Isolasi `.cm-table-main` dengan font 22px bold-800 | [`style.css`](web_app/static/style.css:1455) |
| 2   | **Top 20 Chi-Square tidak sejajar di HP** | P0       | Dynamic column width berbeda saat stack vertikal | `table-layout: fixed` + absolute width             | [`style.css`](web_app/static/style.css:1523) |
| 3   | **Badge NON-SPAM terpotong di HP**        | P0       | Text wrapping karena viewport sempit             | `white-space: nowrap` + font 11px                  | [`style.css`](web_app/static/style.css:1598) |
| 4   | **Modal perbandingan transparan**         | P1       | `--card-bg` punya 50% opacity tanpa backdrop     | Background solid + `backdrop-filter: blur(8px)`    | [`style.css`](web_app/static/style.css:892)  |
| 5   | **Tab "Riwayat (11)" terpotong di HP**    | P1       | `max-content` width melebihi viewport            | `width: 100%` + padding kompak di ≤600px           | [`style.css`](web_app/static/style.css:1411) |

---

#### 3.3 Responsive Design Improvements

**Mobile (≤600px) Optimizations:**

| Area                  | Improvement       | Before             | After                                     |
| --------------------- | ----------------- | ------------------ | ----------------------------------------- |
| **Tab Menu**          | Tidak terpotong   | Text overflow      | Font 12px, width 100%, padding kompak     |
| **Confusion Matrix**  | Angka besar       | 13px regular       | 22px bold-800 (isolated `.cm-table-main`) |
| **Per-Class Table**   | Readable metrics  | 13px               | 16px (isolated `.per-class-table-main`)   |
| **Top 20 Chi-Square** | Alignment perfect | Misaligned columns | `table-layout: fixed`, absolute width     |
| **Badges**            | No text wrap      | Badge terpotong    | `white-space: nowrap`, font 11px          |
| **Body Padding**      | Compact layout    | 30px               | 16px (maximize screen estate)             |

**File:** [`style.css`](web_app/static/style.css:1400-1650) — Media query `@media (max-width: 600px)`

---

### Summary of Changes

**Backend:**

- ✅ New module [`_shared.py`](web_app/_shared.py) — 187 lines, eliminates 240 lines duplication
- ✅ Memory leak fixes, zombie job cleanup, VRAM optimization

**Frontend:**

- ✅ JS modularization: 2400 lines → 4 files (400-800 lines each)
- ✅ Accessibility: Reduced motion, keyboard nav, tooltips, contrast fixes
- ✅ Performance: Layout animations fixed, memory cleanup, exponential backoff polling

**New Features:**

- ✅ Sortable batch evaluation table with visual indicators
- ✅ Quick preset selector (Fast/Full)
- ✅ Tooltips for table headers
- ✅ CSV preview before training
- ✅ Visual sort indicators (⇅▲▼)

**Bug Fixes:**

- ✅ 5 critical mobile responsiveness issues resolved
- ✅ Confusion Matrix font size isolation
- ✅ Modal transparency fixed
- ✅ Tab menu overflow fixed

**Files Modified:** 12 files total

- Backend: [`_shared.py`](web_app/_shared.py) (new), [`app.py`](web_app/app.py), [`evaluator.py`](web_app/evaluator.py), [`model_pipeline.py`](web_app/model_pipeline.py)
- Frontend: [`utils.js`](web_app/static/js/utils.js), [`mode_text.js`](web_app/static/js/mode_text.js), [`mode_csv.js`](web_app/static/js/mode_csv.js), [`history.js`](web_app/static/js/history.js)
- UI: [`index.html`](web_app/templates/index.html), [`style.css`](web_app/static/style.css)
- Docs: [`DOKUMENTASI.md`](DOKUMENTASI.md), [`UI_UX_AUDIT_REPORT.md`](UI_UX_AUDIT_REPORT.md) (new)

---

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

### Metode 1 — Tanpa Domain Adaptation

| Model       | Akurasi | Presisi | Recall | F1-Score | Threshold |
| ----------- | ------- | ------- | ------ | -------- | --------- |
| Naive Bayes | ~51.5%  | 53.58%  | 51.5%  | 43.26%   | ~0.66     |
| XGBoost     | ~48%    | 47.87%  | 48%    | 47.19%   | ~0.59     |

### Metode 2 — Domain Adaptation 30% (Final)

| Model       | Akurasi | Presisi | Recall | F1-Score | Threshold |
| ----------- | ------- | ------- | ------ | -------- | --------- |
| Naive Bayes | **77%** | 81.4%   | 77%    | 76.17%   | 0.51      |
| XGBoost     | **93%** | 93.08%  | 93%    | **93%**  | 0.64      |

**Confusion Matrix XGBoost (Metode 2):** TN=333, FP=17, FN=32, TP=318
**Config:** Train=5.728 email | Adapt=300 (30%) | Test=700 | GPU CUDA RTX 3050

**Eksperimen Rasio Adaptasi (dari riwayat web app):**

- 20% → XGB M2: 91.38%
- 30% → XGB M2: **93%** (dipakai di skripsi)
- 40% → XGB M2: 93.5%
- 50% → XGB M2: 93%

---

## 4. Dataset

| File                          | Keterangan                                   | Jumlah       |
| ----------------------------- | -------------------------------------------- | ------------ |
| `emails.csv`                  | Dataset training utama (Kaggle, era 2000-an) | 5.728 email  |
| `data_test_berlabel_awal.csv` | Dataset test email pribadi modern (sep=`;`)  | 2.500 email  |
| `data/enron_spam_data.csv`    | Dataset tambahan (tidak dipakai di final)    | 33.716 email |
| `data/Phishing_Email.csv`     | Dataset tambahan (untuk uji web app)         | 18.650 email |

**Balancing test set:** 500 Non-Spam + 500 Spam = 1.000 email
**Label kolom:** `emails.csv` → `text`, `spam` (0/1) | `data_test_berlabel_awal.csv` → `Text`, `Label` (0/1, sep=`;`)

---

## 5. Pipeline ML (Identik Kedua Skrip)

### Preprocessing

```
lowercase → urltoken → emailtoken → pricetoken → longnum → numtoken → bersihkan simbol
```

### Fitur Lengkap

**A. TF-IDF**

- Word: unigram+bigram, max_features=20.000, min_df=2, max_df=0.85, sublinear_tf=True
- Char: char_wb, ngram(3,5), max_features=8.000, min_df=3, max_df=0.90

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

**C. Keyword Spam (35 fitur binary)**
urgent, immediately, free, offer, winner, won, guarantee, bonus, prize, cash,
congratulations, selected, limited, exclusive, deal, discount, save, earn, income,
money, profit, investment, million, percent, risk, verify, account, password, bank,
credit, loan, pharmacy, pills, medication, weight, diet, click, unsubscribe

**D. SelectKBest Chi-Square (untuk NB saja)**

- k=12.000 (pilih 12.000 fitur terbaik dari 20.000 word TF-IDF)

**Total fitur:**

- NB: 12.000 (setelah SelectKBest)
- XGB: ~28.051 (20k word + 8k char + 51 struktural/keyword)

### Hyperparameter XGBoost Metode 2

```python
n_estimators=3000, learning_rate=0.02, max_depth=6,
scale_pos_weight=ratio, subsample=0.75, colsample_bytree=0.6,
gamma=0.5, reg_alpha=0.1, reg_lambda=2.0, min_child_weight=5,
tree_method='hist', device='cuda', early_stopping_rounds=80
```

---

## 6. Struktur File Proyek

```
Code_Spam_Email/
├── NB_XGB_PURE.py              ← Metode 1 FINAL (tidak diubah)
├── NB_XGB_MIX_IMPROVED.py      ← Metode 2 FINAL
├── NB_XGB_ADAPT_RATIO_EXPERIMENT.py ← Skrip uji rasio adaptasi
├── DOKUMENTASI.md              ← File ini
│
├── data/                       ← Folder seluruh dataset
│   ├── emails.csv              ← Dataset training utama (5.728 email)
│   ├── data_test_berlabel_awal.csv ← Dataset test email pribadi (2.500 email)
│   ├── full_data_test_berlabel_awal.csv
│   ├── enron_spam_data.csv     ← Dataset tambahan
│   └── Phishing_Email.csv      ← Dataset tambahan
│
├── eval_results/               ← Hasil eksekusi model (CSV logs)
│   ├── NB_XGB_PURE.csv
│   ├── NB_XGB_MIX_IMPROVED.csv
│   └── NB_XGB_ADAPT_RATIO_EXPERIMENT.csv
│
├── grafik_skripsi/             ← Kumpulan file output visual / grafik (.png)
│   └── Gambar_IV_*.png
├── models/
│   └── webapp_models/          ← Model tersimpan untuk web app Mode Teks
│       ├── nb_model.joblib
│       ├── xgb_model.joblib
│       ├── tfidf_word.joblib
│       ├── tfidf_char.joblib
│       ├── selector.joblib
│       └── thresholds.joblib
│
├── web_app/                    ← WEB APP FLASK (SUDAH SELESAI)
│   ├── app.py                  ← Server Flask + job system + semua endpoint
│   ├── _shared.py              ← ⭐ MODUL BERSAMA — preprocessing, features, utilities (Phase 1)
│   ├── evaluator.py            ← Pipeline ML batch + predict single
│   ├── model_pipeline.py       ← Model tersimpan untuk Mode Teks
│   ├── run_eval_worker.py      ← Worker subprocess (CUDA-safe)
│   ├── experiment_history.json ← Riwayat eksperimen (persist di disk)
│   ├── last_csv_result.json    ← Hasil CSV terakhir (persist di disk)
│   ├── saved_models/           ← ⭐ FOLDER BARU — model hasil training CSV (PERMANEN)
│   │   ├── models_metode1.joblib  ← Model Metode 1 dari run terakhir
│   │   └── models_metode2.joblib  ← Model Metode 2 dari run terakhir
│   ├── static/
│   │   ├── chart.min.js        ← Chart.js lokal (tidak butuh internet)
│   │   ├── style.css           ← File CSS UI, Dark Mode, & Styling (2000+ lines, refactored Phase 2)
│   │   ├── script.js.backup    ← Backup JS monolitik lama (deprecated)
│   │   └── js/                 ← ⭐ MODULAR JS (Phase 2) — 2400 lines split to 4 files
│   │       ├── utils.js        ← ~400 lines — Fungsi bantuan & UI global
│   │       ├── mode_text.js    ← ~600 lines — Logika UI Mode Teks tunggal & batch
│   │       ├── mode_csv.js     ← ~800 lines — Logika UI Evaluasi CSV & Rendering Chart
│   │       └── history.js      ← ~600 lines — Sistem Riwayat & Side-by-side Comparison
│   └── templates/
│       └── index.html          ← Kerangka UI Web App (Sangat Rapi)
│
└── Gambar_IV_*.png             ← 9 grafik hasil evaluasi untuk skripsi
```

---

## 7. Web App — Cara Menjalankan

```cmd
cd D:\skripsi\skripsi_spam\Code_Spam_Email
.venv\Scripts\python.exe web_app/app.py
```

Buka browser: **http://localhost:5000**
Stop: `Ctrl+C` di terminal.

**Python:** 3.11 | **Framework:** Flask | **GPU:** NVIDIA RTX 3050 (CUDA)

---

## 8. Web App — Fitur Lengkap

### Tab 1 — Mode Teks

- Prediksi satu email menggunakan **model tersimpan** di disk
- Hasil: NB + XGBoost, probabilitas, threshold, confidence
- **Rekomendasi Final** — ikuti XGBoost (akurasi 93%) jika berbeda dengan NB (77%)
- **Indikator** — kata kunci spam/ham, pola struktural
- **Mode Batch** — pisahkan email dengan baris kosong, prediksi banyak email sekaligus
- Export hasil batch sebagai CSV
- ⭐ **Highlight Kata Spam** — setelah analisis, kata-kata indikator spam (free, win, urgent, dll) di-highlight merah di bawah hasil
- ⭐ **Tombol Salin Hasil** — tombol 📋 di banner hasil, salin seluruh hasil (label, probabilitas, teks) ke clipboard

### Tab 2 — Mode CSV

**Sub-mode upload:**

| Mode                        | Training            | Test              |
| --------------------------- | ------------------- | ----------------- |
| Hanya Upload Test (default) | emails.csv bawaan   | CSV diupload      |
| Upload Train + Test         | CSV training custom | CSV test terpisah |

**Parameter yang bisa diatur:**

- Metode 1 / Metode 2 (checkbox, bisa keduanya)
- Rasio Adaptasi (10-50%, default 30%)
- Bobot Instance (2-20×, default 8×)
- **Balancing Training:** Jumlah Non-Spam dan Spam training (0=semua)
- **Balancing Test:** Jumlah Non-Spam dan Spam test (0=semua)
- Mode- Perbandingan performa _side-by-side_ untuk metrik utama.
- Tombol **Terapkan Model Ini** jika ingin menggunakan setelan dari eksperimen tersebut (opsional, untuk _future use_).

### UI / UX / Tema

- **Tema Dark Mode (VS Code / Linear Style)** — palet abu-abu/slate gelap yang modern dan nyaman di mata. Dilengkapi dengan dua tombol toggle (atas & bawah) yang ter-sinkronisasi. Seluruh komponen, termasuk _info-chip_ keterangan model, memiliki kontras gelap/terang yang disesuaikan secara khusus.
- **Standar Confusion Matrix** — Tabel CM sudah menggunakan warna _Best Practice_ global (Hijau/Success untuk Prediksi Benar (TP/TN) dan Merah/Danger untuk Prediksi Salah (FP/FN)) beserta animasi transisi dan efek _hover_ interaktif.
- **Efisiensi Ruang (Layout)** — Tabel Top 20 Fitur Chi-Square dibagi menjadi dua kolom berdampingan secara responsif agar tidak memakan terlalu banyak ruang vertikal ke bawah.
- **Micro-interactions** — Hover tooltip instan untuk nama eksperimen, transisi halus pada _progress bar_, dan kotak dialog/notifikasi tanpa mem-blok layar.
- **Keterbacaan** — Banner _consensus_ spam disesuaikan warnanya agar tidak "sakit mata" saat berada di _Dark Mode_. Background log terminal bersifat statis (pekat gelap) di semua mode.
- **Code Refactoring & Clean Architecture** — File Antarmuka Pengguna telah dipisah secara rapi menggunakan pendekatan modern `index.html` (kerangka), `style.css` (gaya & layout UI), dan `script.js` (logika _client-side_).

**Statistik dataset** — setelah upload CSV, langsung tampil chip: total, Non-Spam, Spam, kolom terdeteksi, rata-rata panjang teks

**Output:**

- Akurasi, Presisi, Recall, F1-Score, Confusion Matrix, Metrik per kelas
- Top 20 fitur Chi-Square (tabel 2 kolom dengan bar proporsional)
- Tabel perbandingan Metode 1 vs 2 dengan delta (▲/▼)
- Progress log realtime saat training

**Setelah selesai:**

- **Uji Email Langsung** — prediksi email menggunakan model yang baru dilatih
- Pilih Metode 1 atau 2 jika keduanya dijalankan. (Opsi akan otomatis terkunci pada metode yang baru saja dilatih).
- ⭐ **Analisis Teks Realtime** — fitur _highlight_ kata indikator spam (merah) juga tersedia pada uji realtime dari model CSV.
- Model hasil training disimpan **PERMANEN** di `web_app/saved_models/` (tidak hilang saat restart localhost)
- Uji realtime tetap tersedia setelah server dimatikan dan dinyalakan ulang
- **Simpan JSON** — download hasil lengkap
- **Simpan CSV** — download ringkasan (kompatibel Excel)
- **Print/PDF** — buka window print-ready

**Persist hasil:**

- Hasil CSV terakhir tersimpan di `last_csv_result.json`
- Tidak hilang saat server dimatikan
- Saat klik **Mulai Evaluasi** baru, `last_csv_result.json` otomatis dihapus agar hasil lama tidak muncul saat refresh
- Reset hanya saat klik tombol Reset atau run ulang

### Tab 3 — Riwayat Eksperimen

- Tabel semua eksperimen dengan kolom: No, Waktu, Preset, Train, Test, Adapt%, Weight, NB M1, XGB M1, NB M2, XGB M2, Waktu(s), Status, Pin/Catatan
- **Sortable** — klik header kolom untuk sort ascending/descending, indikator ▲/▼/⇅
- **Tooltips kolom** — hover header tabel untuk melihat penjelasan tiap kolom
- Default urutan: No terlama (No.1) di atas
- **Grafik bar chart** — perbandingan akurasi/F1 antar eksperimen (kelompok 4 bar per run)
- ⭐ **Pencarian/Filter** — kotak pencarian real-time, mencari di semua kolom (waktu, preset, akurasi, status, catatan, nama eksperimen, dll)
- ⭐ **Perbandingan dinamis** — centang 2 atau lebih run, klik Bandingkan; modal menampilkan:
  - Info card tiap run (nama, waktu, parameter) dengan warna berbeda
  - Tabel metrik lengkap dengan nilai tertinggi di-highlight hijau tebal
  - Bar chart perbandingan Akurasi & F1 semua run (menggunakan Chart.js)
- ⭐ **Pin/Bintang eksperimen** — klik ☆ untuk menandai run penting (★ kuning); baris di-highlight kuning, tersimpan di localStorage
- ⭐ **Nama eksperimen di tabel** — kolom Waktu punya garis bawah titik-titik biru jika ada nama; hover → tooltip dark muncul instan (tanpa delay browser)
- **Catatan per eksperimen** — klik ✎ untuk edit catatan singkat, tersimpan ke server
- Export CSV riwayat
- Hapus semua riwayat
- **Persist di disk** — `experiment_history.json`, tidak hilang saat server restart

### Fitur Global

- **Dark Mode** — toggle di footer, disimpan ke localStorage; warna pin bintang menyesuaikan (kuning amber di dark mode)
- **Refresh aman** — hasil CSV, job ID, dan dark mode preference tersimpan

---

## 9. Arsitektur Teknis Web App

### 9.1 Backend Architecture (Updated Phase 1)

```
Flask App (app.py)
  │
  ├── Routes (HTTP Endpoints)
  │   ├── GET  /                    → index.html
  │   ├── POST /predict             → prediksi satu email (model tersimpan)
  │   ├── GET  /status              → threshold model tersimpan
  │   ├── POST /evaluate            → upload CSV, mulai job async → return job_id
  │   ├── GET  /job/<id>            → polling status + progress + hasil
  │   ├── POST /job/<id>/cancel     → batalkan training yang sedang berjalan
  │   ├── GET  /active_job          → cek job yang sedang running (untuk auto-resume)
  │   ├── POST /predict_job         → prediksi email dari model job
  │   ├── GET  /job_models/<id>     → cek model tersedia di job
  │   ├── POST /dataset_preview     → statistik CSV sebelum training
  │   ├── GET  /history             → daftar riwayat eksperimen
  │   ├── POST /history/clear       → hapus semua riwayat
  │   ├── POST /history/note        → simpan catatan per eksperimen
  │   ├── GET  /last_result         → hasil CSV terakhir dari disk
  │   └── POST /last_result/clear   → hapus hasil tersimpan
  │
  ├── ML Pipeline Modules
  │   ├── _shared.py (NEW)          → ⭐ Shared utilities (187 lines)
  │   │   ├── Constants: SPAM_KW, HAM_PLATFORMS
  │   │   ├── preprocess()          → Text preprocessing
  │   │   ├── build_features()      → 13 structural + keyword (M1=44, M2=38) features
  │   │   └── find_optimal_threshold() → F1-score optimization
  │   ├── model_pipeline.py         → Mode Teks (single/batch prediction)
  │   └── evaluator.py              → Mode CSV (batch evaluation)
  │
  └── Job System
      └── Subprocess (run_eval_worker.py)
          └── CUDA-safe (main thread sendiri)
              → tulis progress.jsonl secara incremental
              → simpan models_metode1.joblib / models_metode2.joblib ke `saved_models/` (PERMANEN)
              → tulis result.json saat selesai
```

**Key Architecture Decisions:**

- **Subprocess untuk XGBoost CUDA:** XGBoost CUDA tidak bisa diinisialisasi dari background thread Flask di Windows
- **Shared module `_shared.py`:** Eliminasi 240 baris duplikasi, single source of truth untuk preprocessing & features
- **Job persistence:** `experiment_history.json`, `last_csv_result.json` persist di disk untuk survive server restart

### 9.2 Frontend Architecture (Updated Phase 2)

```
index.html (1046 lines)
  │
  ├── Sequential JS Loading (modular, lines 1043-1046)
  │   ├── utils.js (~400 lines)       → Global utilities, dark mode, toast, escapeHtml
  │   ├── mode_text.js (~600 lines)   → Single/batch prediction, highlight spam, copy results
  │   ├── mode_csv.js (~800 lines)    → CSV upload, evaluation, Chart.js, Top 20 Chi-Square
  │   └── history.js (~600 lines)     → Sortable table, search/filter, comparison modal, pin
  │
  ├── CSS (style.css, 2000+ lines)
  │   ├── Variables & Resets
  │   ├── Layout & Grid
  │   ├── Components
  │   ├── Dark Mode Overrides
  │   └── Media Queries (≤600px mobile)
  │
  └── Chart.js (local, chart.min.js)
      └── Visualisasi grafik perbandingan akurasi/F1
```

**Modularization Benefits:**

- ✅ **Separation of concerns:** Setiap file fokus 1 tanggung jawab
- ✅ **Maintainability:** Bug fix di 1 concern tidak impact file lain
- ✅ **Debuggability:** Console errors langsung point ke file spesifik
- ✅ **Performance:** Browser parallel-download 4 file kecil vs 1 file 2400 baris

---

## 10. Preset Mode Training

|                    | Fast         | Full             |
| ------------------ | ------------ | ---------------- |
| TF-IDF Word        | 10.000 fitur | 20.000 fitur     |
| TF-IDF Char        | 4.000 fitur  | 8.000 fitur      |
| SelectKBest k      | 6.000        | 12.000           |
| XGB n_estimators   | 500          | 3.000            |
| XGB learning_rate  | 0.05         | 0.02             |
| XGB early_stopping | 30           | 80               |
| Estimasi waktu     | ~1-2 menit   | ~10-30 menit     |
| Hasil vs skripsi   | Lebih ringan | **100% identik** |

**Mode Full dengan data_test_berlabel_awal.csv (500+500) = hasil SAMA dengan NB_XGB_MIX_IMPROVED.py pada dataset ini.**

> **[AUDIT 27 Sep 2026] Catatan akurasi klaim.** Ada 3 perbedaan parameter kecil antara web app dan skrip skripsi yang perlu diketahui:
> 1. **Range threshold**: skrip M2 memakai `np.arange(0.15, 0.85)` sedangkan `_shared.py` memakai `np.arange(0.10, 0.95)`. Pada dataset skripsi, optimum jatuh di dalam irisan kedua range (NB=0.51, XGB=0.64) sehingga hasilnya identik. Untuk dataset lain, hasil BISA berbeda bila optimum jatuh di 0.10-0.14 atau 0.85-0.94.
> 2. **`max_bin` & `deterministic_histogram`**: web app menambahkan dua parameter ini (256 + True untuk data ≤10.000 baris); skrip skripsi memakai default XGBoost. Pada dataset skripsi hasilnya tetap sama, tetapi secara teknis bukan "identik mutlak".
> 3. **Char TF-IDF M1 preset fast**: `max_features=4.000` (skrip = 10.000). Preset **Full** memakai 10.000 sehingga identik.
>
> Kesimpulan: klaim "100% identik" berlaku **untuk dataset skripsi dengan preset Full**. Jangan mengklaim identik untuk dataset/preset lain.

---

## 11. Format CSV yang Didukung

Deteksi kolom otomatis. Label yang dikenali:
`spam/ham`, `0/1`, `phishing/legitimate`, `phishing email/safe email`, `malicious/benign`, `junk/normal`, `yes/no`, `true/false`

| Dataset                       | Kolom Teks   | Kolom Label  | Format                    |
| ----------------------------- | ------------ | ------------ | ------------------------- |
| `emails.csv`                  | `text`       | `spam`       | 0/1                       |
| `enron_spam_data.csv`         | `Message`    | `Spam/Ham`   | ham/spam                  |
| `Phishing_Email.csv`          | `Email Text` | `Email Type` | Safe Email/Phishing Email |
| `data_test_berlabel_awal.csv` | `Text`       | `Label`      | 0/1, sep=`;`              |

---

## 12. Bug yang Pernah Ditemui & Solusinya

| Bug                                                | Penyebab                                                              | Solusi                                                                                     |
| -------------------------------------------------- | --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| Mode Teks server crash                             | XGB model tersimpan di CUDA, input CPU                                | `set_params(device='cpu')` setelah load                                                    |
| Mode CSV Metode 2 hang                             | XGBoost CUDA tidak bisa dari Flask thread                             | Ganti threading → subprocess                                                               |
| NaN di result.json tidak terbaca                   | JSON standar tidak kenal NaN                                          | Sanitasi NaN→null di worker + retry parse                                                  |
| Subprocess pakai Python sistem                     | CWD salah saat launch                                                 | Hardcode `.venv/Scripts/python.exe`                                                        |
| `f.score is null` error JS                         | null dari sanitasi NaN di buildTop20                                  | Filter `validFeatures` sebelum render                                                      |
| Consensus banner salah                             | Voting 1+0=SPAM meski XGB NON-SPAM                                    | Banner ikuti rekomendasi XGBoost                                                           |
| Fungsi drag/drop tidak defined                     | Inline event handler dipanggil sebelum script dimuat                  | Inline handler langsung pakai variabel global                                              |
| Duplikat fungsi JS                                 | Override pattern `_orig` membuat infinite loop                        | Hapus semua duplikat, gabungkan langsung                                                   |
| Riwayat hilang saat restart                        | Disimpan di memori Python                                             | Simpan ke `experiment_history.json` di disk                                                |
| Hasil CSV hilang saat restart                      | Tidak persisted                                                       | Simpan ke `last_csv_result.json` di disk                                                   |
| Top 20 Chi-Square < 20                             | NaN difilter setelah sort                                             | Filter NaN**sebelum** sort di evaluator.py                                                 |
| Progress log tak terlihat (dark)                   | CSS dark mode tidak cover `.progress-log`                             | Tambah `body.dark .progress-log` CSS                                                       |
| Model uji realtime hilang setelah restart          | Disimpan di temp dir yang terhapus saat server mati                   | Pindah ke `web_app/saved_models/` permanen                                                 |
| Hasil CSV muncul lagi setelah run baru             | `last_csv_result.json` tidak dihapus saat run baru                    | Hapus file saat `startEval()` dimulai                                                      |
| `renderCsvResults is not defined`                  | Fungsi hilang karena edit, IIFE dipanggil sebelum definisi            | Restore fungsi + pindah ke DOMContentLoaded                                                |
| Kebocoran latar belakang putih di bawah            | `body { background-color: transparent }` membocorkan tag `html` putih | Set background-color ke `var(--body-bg) !important` di `html` dan `body`                   |
| Gradasi judul teks bermasalah                      | `background-clip: text` tidak kompatibel di browser tertentu          | Ubah judul H1 menggunakan warna solid `var(--primary)`                                     |
| Ukuran font tabel meluber                          | Override `.cm-table td` meluber ke tabel perbandingan & riwayat       | Isolasi selector spesifik ke `.cm-table-main` & `.per-class-table-main`                    |
| Popup perbandingan bertumpuk transparan            | Variabel `--card-bg` memiliki opacity 50% tanpa backdrop-filter       | Set background solid `var(--body-bg) !important` pada `.modal-content` & blur pada overlay |
| Tab menu "Riwayat" terpotong di HP                 | Menu tab menggunakan `width: max-content` yang melebihi viewport HP   | Ubah `.tabs` menjadi `width: 100%` di media query HP & kecilkan padding tombol             |
| Kolom Top 20 Chi-Square tidak sejajar              | Ukuran kolom dinamis berbeda saat tabel menumpuk vertikal di HP       | Terapkan `table-layout: fixed` & lebar piksel absolut pada kolom tabel                     |
| Badge `NON-SPAM` terpotong di HP                   | Padding lebar & teks panjang memicu pembungkusan baris baru           | Set `white-space: nowrap !important` & kecilkan ukuran badge ke `11px` di HP               |
| Pilihan data riwayat tetap terbuka saat pindah tab | Status `_selectMode` tidak di-reset saat berganti halaman/tab         | Tutup mode pilih data otomatis di `switchTab()` jika tab tujuan bukan riwayat              |

---

## 13. Visualisasi yang Dihasilkan Skrip Skripsi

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

## 14. Narasi Siap Pakai untuk BAB 4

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

## 15. Cara Menjalankan Skrip Skripsi (bukan web app)

```cmd
cd D:\skripsi\skripsi_spam\Code_Spam_Email

# Metode 1
.venv\Scripts\python.exe NB_XGB_PURE.py

# Metode 2
.venv\Scripts\python.exe NB_XGB_MIX_IMPROVED.py
```

Output: file CSV hasil + 4/5 file PNG grafik.

---

## 16. Informasi Teknis

| Item     | Detail                                  |
| -------- | --------------------------------------- |
| GPU      | NVIDIA RTX 3050 (CUDA)                  |
| Python   | 3.11, virtual env `.venv`               |
| XGBoost  | tree_method='hist', device='cuda'       |
| Flask    | Development server, port 5000           |
| Chart.js | v4.4.0, file lokal di `web_app/static/` |

**Dependensi web app:**

```
flask>=3.0.0, scikit-learn>=1.5.0, xgboost>=2.0.0
scipy>=1.14.0, pandas>=2.2.0, numpy>=1.26.0, joblib>=1.4.0
```

---

## 17. Status Saat Ini & Checklist Web App

### Sudah Selesai ✅

- [x] Metode 1 (NB_XGB_PURE.py) — hasil final + visualisasi lengkap
- [x] Metode 2 (NB_XGB_MIX_IMPROVED.py) — hasil final + visualisasi lengkap
- [x] 9 file PNG grafik tersimpan
- [x] Web app Flask localhost — semua fitur berjalan
- [x] Mode Teks: prediksi + rekomendasi XGBoost + indikator + batch prediksi
- [x] Mode Teks: highlight kata spam (merah) di body teks setelah analisis
- [x] Mode Teks: tombol Salin Hasil ke clipboard
- [x] Mode CSV: evaluasi batch + balancing train/test + fast/full preset
- [x] Mode CSV: field Nama Eksperimen (opsional) sebelum mulai evaluasi
- [x] Prediksi realtime dari model job yang baru dilatih
- [x] Riwayat eksperimen persist di disk + sortable + tooltips header kolom
- [x] Riwayat: pencarian/filter real-time di semua kolom
- [x] Riwayat: perbandingan dinamis ≥2 run + tabel highlight + bar chart
- [x] Riwayat: pin/bintang eksperimen penting (localStorage)
- [x] Riwayat: nama eksperimen tampil via tooltip instan (JS fixed-position)
- [x] Riwayat: catatan per eksperimen (edit + simpan ke server)
- [x] Grafik bar chart di modal perbandingan (Chart.js)
- [x] Hasil CSV terakhir persist di disk (tidak hilang saat restart)
- [x] Dark mode, dataset stats preview, progress bar, cancel job, auto-resume
- [x] Dark mode: warna pin bintang dan baris pinned menyesuaikan
- [x] Export JSON, CSV, Print/PDF, Chi-Square PNG
- [x] Top 20 Chi-Square selalu tepat 20 fitur valid
- [x] Mode Full = 100% identik hasil skrip skripsi
- [x] Adaptive polling, lazy load, background pipeline load
- [x] Tombol Cancel training + auto-resume saat halaman di-refresh
- [x] Model uji realtime tersimpan permanen di `web_app/saved_models/`
- [x] Hapus BERT model (hemat 420 MB)
- [x] UI Premium (glassmorphism, dot-grid bg, dark theme, font Archivo + JetBrains Mono)
- [x] Confusion Matrix angka besar & bold (22px, weight 800) — hanya CM utama
- [x] Tabel per-kelas diperbesar (16px) — diisolasi dari tabel lain
- [x] Modal perbandingan riwayat: latar solid + blur overlay (anti-transparan)
- [x] Responsif HP: tab menu tidak terpotong, body padding kompak
- [x] Top 20 Chi-Square: 2 kolom sejajar sempurna di HP (table-layout fixed)
- [x] Badge NON-SPAM tidak terpotong di HP (white-space nowrap)
- [x] Auto-reset mode pilih data saat pindah tab

---

## 18. Konteks untuk AI Assistant Baru

Jika kamu adalah AI assistant baru yang membaca dokumen ini, berikut hal penting:

1. **Proyek ini adalah skripsi sarjana**, bukan proyek komersial — prioritaskan akurasi akademis
2. **Semua kode sudah berjalan** — jangan ubah pipeline ML inti (`NB_XGB_PURE.py` dan `NB_XGB_MIX_IMPROVED.py`)
3. **Web app ada di `web_app/`** — Flask localhost, bukan production
4. **Virtual environment** ada di `.venv/` — selalu gunakan `.venv\Scripts\python.exe`
5. **GPU CUDA tersedia** tapi hanya bisa diinisialisasi dari main thread — web app menggunakan subprocess untuk menghindari hang
6. **Bahasa skripsi:** Indonesia (kode tetap dalam bahasa Inggris/campuran)
7. **File persist penting:**
   - `web_app/experiment_history.json` — riwayat semua eksperimen
   - `web_app/last_csv_result.json` — hasil CSV terakhir
   - `web_app/saved_models/` — model hasil training CSV permanen (`models_metode1.joblib`, `models_metode2.joblib`), dipakai untuk uji realtime setelah restart
   - `models/webapp_models/` — model tersimpan untuk Mode Teks
8. **Balancing menggunakan `random_state=42`** (seed tetap) untuk reprodusibilitas — ini disengaja agar hasil identik tiap run dengan data yang sama
9. **Alur balancing test set:**
   - Data test di-sample acak dengan seed 42
   - Untuk domain adaptation: **30% pertama dipakai adaptasi** (stratified), **70% sisanya untuk evaluasi**
10. **Untuk menjalankan web app:** `cd D:\skripsi\skripsi_spam\Code_Spam_Email && .venv\Scripts\python.exe web_app/app.py` lalu buka http://localhost:5000

## 19. Update Terbaru (25 Juni 2026)

### Fitur Baru Web App

| #   | Fitur                          | Lokasi      | Keterangan                                                                                                          |
| --- | ------------------------------ | ----------- | ------------------------------------------------------------------------------------------------------------------- |
| 1   | **Highlight kata spam**        | Mode Teks   | Kata indikator spam di-highlight merah setelah analisis                                                             |
| 2   | **Tombol Salin Hasil**         | Mode Teks   | Salin label, probabilitas, teks ke clipboard dalam satu klik                                                        |
| 3   | **Nama Eksperimen**            | Mode CSV    | Field opsional sebelum evaluasi; tersimpan di riwayat & modal perbandingan                                          |
| 4   | **Tooltips header kolom**      | Tab Riwayat | Hover header → penjelasan singkat tiap kolom                                                                        |
| 5   | **Pencarian riwayat**          | Tab Riwayat | Filter real-time di semua kolom (waktu, preset, akurasi, catatan, dll)                                              |
| 6   | **Perbandingan ≥2 run**        | Tab Riwayat | Perbandingan dinamis dengan nilai highlight hijau + bar chart Chart.js                                              |
| 7   | **Pin/Bintang eksperimen**     | Tab Riwayat | Tandai run penting; baris highlight kuning, tersimpan di localStorage                                               |
| 8   | **Tooltip nama instan**        | Tab Riwayat | Hover kolom Waktu → tooltip dark muncul tanpa delay (JS fixed-position)                                             |
| 9   | **UI Checkbox Dinamis**        | Tab Riwayat | Checkbox tabel disembunyikan secara default, hanya muncul saat tombol "Pilih Data" diklik agar lebih rapi           |
| 10  | **Tombol Responsif (.btn-sm)** | Tab Riwayat | Mengecilkan padding/font tombol di header riwayat agar tidak membentur layout (tetap 1 baris) saat mode pilih aktif |

### Bug Fix

| Bug                                                  | Solusi                                                                                                                    |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| Indikator tab Mode CSV tidak aktif saat pertama buka | Fixed `switchTab()` CSS class handling                                                                                    |
| Contoh Spam Phishing Bank terdeteksi NON-SPAM        | Diganti contoh Spam Obat Murah yang reliabel terdeteksi kedua model                                                       |
| Tooltip CSS `::after` terpotong oleh overflow tabel  | Diganti JS tooltip `position:fixed` yang tidak terpengaruh overflow                                                       |
| Warna bintang pin nabrak di dark mode                | Eksplisit `#fbbf24` amber untuk dark, `#f59e0b` untuk light                                                               |
| Baris pinned background tidak cocok dark mode        | Tambah `body.dark tr.pinned-row { background: #292619 }`                                                                  |
| Warna teks indikator tidak terlihat                  | Menyesuaikan kontras warna teks indikator agar mudah dibaca                                                               |
| Pembaruan Contoh Teks                                | Menambahkan contoh spam baru (Diskon/Event Game) dan 3 contoh normal baru (IBM SkillsBuild, GitHub Copilot, Tugas Kampus) |

### Penambahan Backend (`app.py`)

- Field `label_name` diterima dari FormData evaluate dan disimpan ke `input.json`
- Field `label_name` dibaca saat build history summary → tersimpan ke `experiment_history.json`
- Field `note` diinisialisasi kosong dalam history summary (sebelumnya tidak ada)

---

## 20. Update Terbaru (26 Juni 2026)

### UI / UX Enhancements

| #   | Fitur                                  | Lokasi                         | Keterangan                                                                                                                                                                             |
| --- | -------------------------------------- | ------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Grid Confusion Matrix Perbandingan** | Tab Riwayat (Modal Bandingkan) | Menampilkan Confusion Matrix (TP, TN, FP, FN) dalam format grid UI modern di bawah grafik perbandingan, untuk visualisasi detail yang lebih baik (dibandingkan sekadar teks di tabel). |
| 2   | **Refaktor Tata Letak Tabel Riwayat**  | Tab Riwayat                    | Memisahkan kolom "Pin/Catatan" agar lebih rapi. Kolom "Pin" dipindahkan letaknya di awal (tepat setelah nomor urut) dan kolom "Catatan" dikembalikan ke bagian paling akhir tabel.     |

---

## 21. Update Terbaru (27 Juni 2026)

### Backend & Performa

| #   | Fitur                          | Lokasi         | Keterangan                                                                                                                                                                                                                                                         |
| --- | ------------------------------ | -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1   | **VRAM Saver (max_bin=128)**   | `evaluator.py` | Optimasi GPU otomatis saat dataset uji melebihi 10.000 baris. Nilai dikembalikan ke `128` (sebelumnya `64`) agar representasi histogram data tetap jelas dan rasional untuk dipertanggungjawabkan saat Sidang Skripsi (mencegah _regularization_ yang berlebihan). |
| 2   | **Perbaikan Dataset Fallback** | `script.js`    | Memperbaiki masalah di mana nama dataset `Custom Train` tidak tersimpan dengan benar dan hanya memunculkan "bawaan". Sekarang, nama asli berkas CSV (seperti `enron_spam.csv` atau `Phishing.csv`) akan tertulis akurat di tabel riwayat.                          |

### Deployment & Portabilitas

| #   | Fitur                             | Lokasi                  | Keterangan                                                                                                                                                                                                                              |
| --- | --------------------------------- | ----------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Auto-Run Script (Plug & Play)** | `Jalankan_Aplikasi.bat` | Skrip otomatis untuk menjalankan aplikasi di laptop Windows mana pun tanpa perlu setup manual. Skrip akan mendeteksi Python, membangun `.venv` baru, menginstal `requirements.txt`, dan menjalankan localhost dengan sekali klik ganda. |
| 2   | **Integrasi GitHub Private**      | Git / GitHub            | Seluruh kode telah dicadangkan (_pushed_) ke repositori GitHub `Spam-Email`.

> **[AUDIT 27 Sep 2026 — KOREKSI]** Klaim lama ("Private" + "dataset CSV diamankan") **TIDAK AKURAT**. Fakta terverifikasi:
> - Repo `Raflyf/Spam-Email` bersifat **PUBLIC**, bukan Private.
> - `.gitignore` memuat pengecualian `!data/emails.csv` dan `!data/data_test_berlabel_awal.csv` sehingga **kedua dataset ikut ter-push** (commit 2 Agustus 2026).
> - `data_test_berlabel_awal.csv` berisi **email pribadi** (nama lengkap, kota domisili, notifikasi akun) → terbuka publik ~8 minggu.
>
> **Tindakan yang diperlukan:** jadikan repo Private, hapus dataset dari riwayat Git (`git filter-repo`), dan perbarui `.gitignore` agar semua `*.csv` diabaikan. Lihat `AUDIT_REPORT_2026-09-27.md` bagian D-1.                                   |

### Penyempurnaan UX & Sinkronisasi (27 Juni 2026 - Lanjutan)

| #   | Fitur                                    | Lokasi                                 | Keterangan                                                                                                                                                                                                                 |
| --- | ---------------------------------------- | -------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Hapus Sekaligus (Batch Delete)**       | `app.py` & `script.js`                 | Penambahan fitur kotak centang dan tombol "Hapus Terpilih" (termasuk seleksi langsung klik pada baris tabel) untuk mempermudah menghapus banyak riwayat eksperimen sekaligus.                                              |
| 2   | **Sinkronisasi Bintang (Pin) ke Server** | `app.py` & `script.js`                 | Status penyematan (Pin) eksperimen tidak lagi disimpan di `localStorage` peramban, melainkan tersinkronisasi di server (backend), sehingga riwayat Pin di laptop juga terbaca persis sama saat diakses lewat HP (Hotspot). |
| 3   | **Optimalisasi Tampilan Mobile (HP)**    | `index.html`, `style.css`, `script.js` | Menyesuaikan tampilan hasil matriks dan perbandingan akurasi, memberikan bungkus batas agar grafik riwayat dapat digeser (horizontal scroll), dan memperbaiki tata letak tombol Mode Gelap (hanya emotikon) agar bersih.   |
| 4   | **Bug-Fix Skrip Peluncuran Otomatis**    | `Jalankan_Aplikasi.bat`                | Memperbaiki _crash_ instan pada terminal dengan memperbaiki sintaks kondisi `if` (masalah penanda kurung) dan menambahkan pengaman paksaan akses root direktori eksekusi `cd /d "%~dp0"`.                                  |
| 5   | **Perbaikan Upload CSV di Android**      | `index.html`                           | Mengubah ekstensi pada input file (`accept=".csv, text/csv, application/vnd.ms-excel"`) untuk mencegah blokir/filter ketat dari OS Android yang sering mengunci file murni berakhiran `.csv`.                              |
| 6   | **Default Mode Training "Full"**         | `index.html`                           | Mengubah _radio button_ bawaan ke mode "Full" agar saat website dimuat ulang, eksperimen selalu berada pada mode terlengkap (identik dengan skrip skripsi asli).                                                           |

### Manajemen AI & Token Saving (27 Juni 2026 - Malam)

| #   | Fitur                         | Lokasi      | Keterangan                                                                                                                                                                                        |
| --- | ----------------------------- | ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Integrasi CLAUDE.md**       | `CLAUDE.md` | Menggabungkan _rules_ proyek ke dalam satu file standar universal yang dikenali oleh berbagai IDE (Cursor, Cline, dll).                                                                           |
| 2   | **Ponytail & Headroom Rules** | `CLAUDE.md` | Menetapkan paksaan (_enforcement_) agar AI selalu menggunakan gaya koding paling efisien (Prinsip YAGNI) dan otomatis memadatkan keluaran (_output_) terminal agar menghemat ribuan token harian. |

## 22. Update Terbaru (28 Juni 2026)

### Visual Feedback Baris Terpilih pada Riwayat

| #   | Fitur                     | Lokasi                     | Keterangan                                                                                                                                                                                                 |
| --- | ------------------------- | -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Row Highlight CSS**     | `web_app/static/style.css` | Menambahkan class `.selected-row` dengan background ungu lembut (`#eef2ff`) + border kiri 3px ungu. Varian khusus untuk baris pinned + selected (gradient kuning → ungu).                                  |
| 2   | **Row Highlight JS Sync** | `web_app/static/script.js` | Fungsi `updateDeleteBtn()` sekarang toggle class `selected-row` pada `<tr>`. Event listener `change` global menangkap toggle dari event delegation (select-all, deselect-all, atau klik baris individual). |

### Anti-Flicker Tab State Sync

| #   | Fitur                         | Lokasi                         | Keterangan                                                                                                                                                                                                                                                                                                                                                                                                |
| --- | ----------------------------- | ------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **MutationObserver Tab Sync** | `web_app/templates/index.html` | Menambahkan inline script di `<head>` yang menggunakan MutationObserver untuk sinkronisasi state tab button dan pane SEBELUM first paint. Mencegah visual flicker saat refresh halaman dengan URL hash (`#csv`, `#history`). Script mengamati DOM mutations, toggle class `.active` pada elemen yang tepat, lalu disconnect — tidak ada CSS `!important` atau race condition dengan deferred `script.js`. |

### Manajemen Pengetahuan & Dokumentasi (Knowledge Management)

Seluruh dokumentasi proyek ini (termasuk file ini) dioptimalkan menggunakan format Markdown (`.md`).
Untuk pengalaman membaca dan menulis yang lebih baik layaknya menyusun Wikipedia pribadi, **sangat disarankan menggunakan aplikasi Obsidian**.
Cukup instal [Obsidian](https://obsidian.md/), lalu pilih _"Open folder as vault"_ dan arahkan ke folder utama skripsi (`Code_Spam_Email`). Obsidian akan secara otomatis membaca, merender struktur tabel, memberikan fitur pencarian yang cepat, serta memperlihatkan peta keterkaitan antar dokumen (_Graph View_).

### Keamanan, Performa & Validasi (28 Juni 2026 - Tambahan)

| #   | Fitur                                  | Lokasi                     | Keterangan                                                                                                                                                                                                                                                                 |
| --- | -------------------------------------- | -------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Validasi Ekstensi & XSS Prevention** | `script.js`                | Menambahkan pengecekan sisi peramban (_client-side_) agar formulir hanya menerima ekstensi `.csv`, serta menerapkan `escapeHtml()` pada render nama file guna menghindari kerentanan _Cross-Site Scripting_ (XSS).                                                         |
| 2   | **Exponential Backoff Polling**        | `script.js`                | Polling status _training_ (`/job/<id>`) kini tidak mem-ping server terus-menerus setiap 2 detik. Interval akan secara cerdas merenggang (bertahap naik menjadi 5-8 detik) jika durasi pelatihannya cukup lama, sehingga secara signifikan menghemat _resource_ CPU server. |
| 3   | **Debounced History Search**           | `script.js`                | Menerapkan fungsi _debounce_ (jeda 300ms) pada kolom pencarian Riwayat Eksperimen. Hal ini mencegah peramban _lag_ atau macet saat pengguna mengetik dengan sangat cepat di kotak pencarian.                                                                               |
| 4   | **Pemisahan Progress Bar M1 & M2**     | `script.js`                | Memisahkan alur indikator _loading_ menjadi `_progressStagesM1` dan `_progressStagesM2` agar taksiran persentase pelacakan lebih sinkron dan realistis sesuai dengan metode yang sedang berjalan.                                                                          |
| 5   | **Memory Leak Prevention**             | `script.js`                | Menambahkan _event listener_ `beforeunload` untuk menetralkan / mematikan objek grafik _Chart.js_ dan timer _polling_ sebelum halaman ditutup (mencegah kebocoran memori RAM peramban).                                                                                    |
| 6   | **Modernisasi Tombol Dark Mode**       | `index.html` & `style.css` | Merombak tombol _Dark Mode_ bulat lama menjadi tombol kapsul (_pill button_) modern yang dilengkapi teks dinamis dan diletakkan strategis berdampingan dengan sub-judul halaman web.                                                                                       |

---

## 23. Update Terbaru (29 Juni 2026)

### Perombakan UI/UX (Linear / Cult UI Aesthetic)

| #   | Fitur                                          | Lokasi                    | Keterangan                                                                                                                                                                                                                                  |
| --- | ---------------------------------------------- | ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Glassmorphism & Opacity Adjustments**        | `style.css`               | Merombak desain kartu (.card) dengan efek kaca (_backdrop-filter blur_) transparan. Opasitas dioptimalkan (80% transparan `rgba(24, 24, 27, 0.80)`) agar teks tetap sangat jelas terbaca meski pada tingkat kecerahan layar HP yang rendah. |
| 2   | **Penyempurnaan Warna Background (Soft Dark)** | `style.css`               | Mengubah warna _background_ utama mode gelap dari hitam pekat (`#09090b`) menjadi _slate black_ abu-abu super gelap (`#111113`) agar lebih ramah di mata dan terasa premium.                                                                |
| 3   | **Penyatuan Card Mode Teks**                   | `index.html`, `script.js` | Menggabungkan hasil akurasi model Naive Bayes dan XGBoost pada Mode Teks ke dalam **satu card besar** terpadu (dipisah dengan garis putus-putus), menggantikan desain lama yang terpisah-pisah.                                             |
| 4   | **Peningkatan Skala Huruf (Readability)**      | `style.css`               | Menaikkan ukuran _font_ secara spesifik pada tabel _Confusion Matrix_ (dari 13px ke 15px) dan tabel Metrik Per Kelas (dari 13px ke 14px) agar angka-angka krusial jauh lebih mudah dibaca.                                                  |

### Bug Fixes & Tata Letak Mobile

| #   | Fitur                               | Lokasi       | Keterangan                                                                                                                                                                                                                                                 |
| --- | ----------------------------------- | ------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Fix Tata Letak Input Mobile**     | `style.css`  | Memperbaiki masalah kotak input "Jumlah Spam Training" yang tidak sejajar horizontal pada layar HP akibat teks label di atasnya terpotong/turun baris. Diselesaikan dengan menerapkan `align-items: end;` pada _CSS Grid_.                                 |
| 2   | **Fix Bug Ikon Toggle Tema Hilang** | `index.html` | Tombol _Dark Mode_ atas sempat kehilangan emotikonnya saat diklik karena JavaScript me-reset struktur SVG `lucide`. Diperbaiki dengan menyeragamkan penggunaan elemen `<span class="theme-icon">🌙</span>` murni untuk kedua tombol toggle atas dan bawah. |
| 3   | **Pemulihan Aksen Warna Card**      | `style.css`  | Memperbaiki garis aksen warna di bagian atas _card_ (seperti merah/hijau/biru) yang sebelumnya hilang karena tertimpa deklarasi `border !important` global.                                                                                                |

---

## 24. Update Terbaru (29 Juni 2026 - Tahap Lanjutan)

### Stabilitas Backend & Keamanan Memori

| #   | Fitur                             | Lokasi   | Keterangan                                                                                                                                                                                                                                               |
| --- | --------------------------------- | -------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Zombie Job Cleanup**            | `app.py` | Menambahkan pembersihan otomatis saat server dijalankan (boot). Jika server Flask mati mendadak saat evaluasi CSV berjalan, _worker_ yang terputus akan ditandai dengan error `result.json` agar _frontend_ tidak terjebak dalam siklus _polling_ abadi. |
| 2   | **Fallback Job Status Sinkron**   | `app.py` | Memaksa penulisan `result.json` ke dalam _disk_ secara sinkron apabila _worker_ gagal atau dihentikan paksa (cancelled), sehingga antarmuka UI menerima umpan balik seketika.                                                                            |
| 3   | **Memory Leak Prevention (Jobs)** | `app.py` | Menghapus referensi memori pekerjaan (`del jobs[job_id]`) secara proaktif segera setelah _worker_ selesai dan data disimpan ke cakram. Ini memastikan RAM server tidak membengkak walau ratusan pengguna melakukan eksperimen berturut-turut.            |

### Pemisahan & Modularisasi Frontend (Skala Besar)

| #   | Fitur                        | Lokasi               | Keterangan                                                                                                                                                                                                       |
| --- | ---------------------------- | -------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Pemecahan Monolitik JS**   | `web_app/static/js/` | Berkas `script.js` raksasa (2.400 baris) telah dipecah secara sistematis menjadi 4 berkas mandiri (`utils.js`, `mode_text.js`, `mode_csv.js`, dan `history.js`) untuk mempermudah perawatan kode jangka panjang. |
| 2   | **Pemuatan Skrip Berurutan** | `index.html`         | Mengganti pemuatan `script.js` tunggal dengan pemanggilan 4 modul JS baru secara berurutan, mempertahankan ruang lingkup _Global Variable_ tetap utuh dan stabil tanpa memecah dependensi bawaan.                |

---

## 25. Update Terbaru (30 Juni 2026)

### UI/UX Polish & Responsivitas HP (Final Pre-Sidang)

| #   | Fitur                                  | Lokasi                     | Keterangan                                                                                                                                                     |
| --- | -------------------------------------- | -------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Confusion Matrix Angka Besar**       | `style.css`                | Angka TN/FP/FN/TP diperbesar menjadi 22px bold-800. Diisolasi menggunakan kelas `.cm-table-main` agar tidak meluber ke tabel riwayat dan perbandingan metode.  |
| 2   | **Tabel Per-Kelas Diperbesar**         | `style.css`                | Sel tabel presisi/recall/F1 per kelas dinaikkan ke 16px. Diisolasi via `.per-class-table-main`.                                                                |
| 3   | **Modal Perbandingan Anti-Transparan** | `style.css`                | Background modal perbandingan riwayat diset solid `var(--body-bg)`. Overlay mendapat `backdrop-filter: blur(8px)` agar konten di belakang buram elegan.        |
| 4   | **Tab Menu Responsif HP**              | `style.css`                | Tab "Riwayat (11)" tidak lagi terpotong di HP. Diterapkan `width:100%` + font 12px + padding kompak di media query ≤600px.                                     |
| 5   | **Top 20 Chi-Square Sejajar di HP**    | `mode_csv.js`, `style.css` | Dua tabel fitur (1-10 dan 11-20) kini sejajar pixel-sempurna saat menumpuk di HP menggunakan `table-layout: fixed` dengan lebar kolom absolut.                 |
| 6   | **Badge NON-SPAM Tidak Terpotong**     | `style.css`                | `white-space: nowrap` + ukuran 11px diterapkan pada badge di tabel per-kelas khusus layar HP.                                                                  |
| 7   | **Auto-Reset Mode Pilih Data**         | `utils.js`                 | Saat pengguna pindah dari tab Riwayat ke tab lain, mode pilih data (`_selectMode`) otomatis di-reset — checkbox disembunyikan, tombol kembali ke "Pilih Data". |

### Verifikasi Fitur (Audit 30 Juni 2026)

| Fitur                                 | Status       |
| ------------------------------------- | ------------ |
| Halaman utama (dark bg, no bleed)     | ✅ Berfungsi |
| Perpindahan tab Mode CSV              | ✅ Berfungsi |
| Riwayat 11 entri termuat              | ✅ Berfungsi |
| Auto-close pilih data saat pindah tab | ✅ Berfungsi |
| Export CSV riwayat                    | ✅ Berfungsi |
| Analisis Mode Teks (klasifikasi spam) | ✅ Berfungsi |
| Console errors                        | ✅ Tidak ada |

---

## 26. Update Publikasi Naskah Ilmiah Jurnal (September 2026)

### A. Format Jurnal SWABUMI (`jurnal_overleaf.tex`)
- **Penerbit:** LPPM Universitas Bina Sarana Informatika.
- **Format:** 2 Kolom (*Two-Column*), Times New Roman, gaya sitasi IEEE.
- **Penyesuaian:** Mengeliminasi tabel Top 20 Chi-Square, menghapus penomoran rumus manual ganda, melengkapi nama dosen pembimbing (`Desi Susilawati, M.Kom.` dan `A. Gunawan, M.Kom.`).

### B. Format Jurnal BETRIK (`jurnal_betrik_overleaf.tex`)
- **Penerbit:** Program Studi Teknik Informatika, Institut Teknologi Pagar Alam (ITPA).
- **Format:** 1 Kolom Murni (*Single Column*), Kertas A4, Margin: Atas 2.5 cm, Bawah 2.5 cm, Kiri 2.2 cm, Kanan 2.2 cm.
- **Tipografi & Spasi:** Font Times New Roman 11pt, spasi 1.5 teks utama, spasi 1 untuk Abstrak dan Daftar Pustaka.
- **Heading Bab:** All Caps, Bold Center, Font 12pt (`PENDAHULUAN`, `METODOLOGI PENELITIAN`, `HASIL DAN PEMBAHASAN` dengan subbab `3.1 Hasil` dan `3.2 Pembahasan`, `KESIMPULAN`, `UCAPAN TERIMA KASIH`, `DAFTAR RUJUKAN`).
- **Tabel & Gambar:** Format `Tabel 1. Nama Tabel` (atas) dengan `Sumber : Data Penelitian (2026)` (bawah); `Gambar 1. Nama Gambar` (bawah).
- **Referensi:** Standar IEEE numerik (`[1]` s.d. `[25]`), 100% tersitir secara berurutan dalam teks, mencakup 2 sitasi internal artikel mutakhir dari Jurnal BETRIK (Harahap et al., 2024 mengenai XGBoost dan Mediansyah et al., 2025 mengenai Naive Bayes) serta literatur internasional 2021--2026.

### C. Format Jurnal MATICS (`jurnal_matics_overleaf.tex`)
- **Penerbit:** Program Studi Teknik Informatika, Fakultas Sains dan Teknologi, Universitas Islam Negeri Maulana Malik Ibrahim Malang (Terakreditasi SINTA, e-ISSN: 2477-2550).
- **Bahasa Wajib:** **English (Bahasa Inggris)** 100% secara penuh (sesuai mandat editorial MATICS sejak 2022).
- **Format & Layout:** 2 Kolom (*Two-Column*), Kertas A4, Margin: Top 2.0 cm, Bottom 2.0 cm, Left 2.0 cm, Right 1.5 cm, Columnsep: 5.1 mm (berbasis IEEE Transactions and Journals standard).
- **Tipografi & Elemen:** Title 24pt bold, Author 11pt, Abstract & Index Terms 9pt bold-italic header, Drop Cap pembuka artikel, Section bertingkat angka Romawi (`I. INTRODUCTION`, `II. RESEARCH METHODOLOGY`, `III. RESULTS AND DISCUSSION`, `IV. CONCLUSION`, `ACKNOWLEDGMENT`, `REFERENCES`).
- **Tabel & Gambar:** Format IEEE `TABLE I` (Small Caps, atas), `Fig. 1.` (bawah). Pemanfaatan `table*` dan `figure*` selebar 2 kolom untuk keterbacaan data multi-kolom yang optimal. Seluruh tabel single-column dibungkus `\resizebox{\columnwidth}{!}{...}` untuk mencegah *column overflow*.
- **Referensi:** Standar IEEE numerik (`[1]` s.d. `[25]`), 100% tersitir secara berurutan dalam teks, mencakup sitasi internal terbitan mutakhir Jurnal MATICS (Novardy et al., 2026 mengenai perbandingan machine learning).
- **Integrasi Header Resmi Halaman Pertama & Standarisasi Placeholder (7 September 2026):**
  - **Jurnal SWABUMI (`jurnal_overleaf.tex`):** Menggunakan format placeholder resmi submission (`Vol.xx No.xx Bulan 202x, pp. xx~xx`), ISSN 2355-990X, E-ISSN 2549-5178, nomor halaman dengan garis horizontal tipis serta konfigurasi `fancyhdr`.
  - **Jurnal MATICS (`jurnal_matics_overleaf.tex`):** Memperbaiki tabrakan header halaman 1 dengan menghapus `\vspace{-1.2cm}` dan menambahkan `\thispagestyle{empty}` setelah `\maketitle` agar *running head* tidak menimpa kotak judul MATICS. Standarisasi metadata ke placeholder submission (`Volume xx, No. x(202x), pp. xx--xx`, `DOI: 10.18860/mat.vxix.xxxx`).
  - **Jurnal BETRIK (`jurnal_betrik_overleaf.tex`):** Mengembalikan nomor volume ke placeholder resmi template (`Vol.xx No. Xx`) disertai banner resmi ITPA (`header_betrik.png`) dan fallback TikZ.
- **Standardisasi Presisi Sesuai Template Word Resmi SWABUMI `template-0(2).docx` (9 September 2026):**
  - **Geometri & Indentasi:** Margin diset persis 3 cm pada seluruh sisi (`left=3cm, right=3cm, top=3cm, bottom=3cm`), lebar kolom seimbang dengan `\columnsep=1cm`, dan indentasi baris pertama diset `\setlength{\parindent}{1.27cm}` (0,5 inci) sesuai ketentuan Microsoft Word bawaan template.
  - **Header & Running Footer:** Mengadopsi tata letak asli template Word: Halaman 2 dst hanya menampilkan nomor halaman di kanan atas (`\fancyhead[R]{\thepage}`) tanpa garis horizontal (`\headrulewidth=0pt`), sedangkan teks identitas jurnal diletakkan di footer kiri bawah (`\fancyfoot[L]{JURNAL SWABUMI, Vol.xx No.xx Bulan 202x: 1--\pageref{LastPage}}`). Halaman 1 dilengkapi status review pada footer kiri bawah (`firstpage`).
  - **Tipografi Judul & Bagian:** Judul artikel diperbesar ke Arial 16pt bold centered, judul seksi dan sub-seksi diset Arial 10pt bold, dan heading Abstrak diformat rata tengah bold-italic.
  - **Daftar Pustaka:** Menerapkan *hanging indent* 1,27 cm pada `\section*{Referensi}` dengan perataan gaya APA.
  - **Penyelesaian Defek Teks Terpotong pada Pendahuluan:** Menambahkan perintah `\clearpage` tepat setelah blok judul dan abstrak ganda (`\twocolumn[...]`). Hal ini mengalokasikan Halaman 1 sebagai halaman muka komprehensif (Judul, Penulis, Afiliasi, Abstrak Inggris, Abstrak Indonesia, dan Footer Status Review), serta memastikan Bab "1. Pendahuluan" dimulai dari baris paling atas Halaman 2 secara utuh, rapi, dan seimbang antarkolom tanpa ada teks yang terpotong.
- **Audit Komparatif & Penyempurnaan Format Jurnal BETRIK dan Jurnal MATICS (9 September 2026):**
  - **Jurnal BETRIK (`jurnal_betrik_overleaf.tex` vs `TEMPLETE JURNAL BETRIK baru (2).docx`):**
    - *Format Dokumen:* Terverifikasi 1 kolom penuh (`onecolumn`), ukuran A4, margin presisi (Atas: 2,5 cm, Bawah: 2,5 cm, Kiri: 2,2 cm, Kanan: 2,2 cm).
    - *Tipografi:* Times New Roman, Judul 16pt Bold Center (maks 12 kata), Penulis 12pt Bold Center, Teks Utama 11pt dengan `1.5 Spasi` (`\onehalfspacing`), dan Judul Bab 12pt Bold Center ALL CAPS.
    - *Header & Footer:* Banner resmi BETRIK ITPA terintegrasi, baris header running head dengan nomor halaman, footer status review (`Received | Accepted | Published Online`) dan `All author`.
    - *Tabel & Gambar:* Menambahkan keterangan `Sumber : Data Penelitian (2026)` pada seluruh Gambar 1 s.d. 5 sehingga seragam dengan Tabel 1 s.d. 5.
    - *Daftar Rujukan:* Diformat dengan indentasi gantung IEEE (*hanging indent*) 0,65 cm dan spasi tunggal.
  - **Jurnal MATICS (`jurnal_matics_overleaf.tex` vs `template_matic_2023.docx`):**
    - *Format Dokumen:* Kelas `IEEEtran` compsoc (2 kolom), ukuran A4, margin presisi sesuai mandat template Word (Top: 20 mm, Bottom: 20 mm, Left: 20 mm, Right: 15 mm, Column Separation: 5,1 mm).
    - *Bahasa & Standar:* 100% Bahasa Inggris akademik formal.
    - *Tipografi:* Title 24pt bold center (`\huge\textbf{...}`), Author 11pt center, Abstract 9pt bold justify, Drop cap 28pt pembuka seksi I (`\IEEEPARstart{E}{lectronic}`), Section Heading huruf kapital romawi (`I. INTRODUCTION`), Caption Gambar 8pt center (`Fig. 1.`), Caption Tabel 8pt small caps center (`TABLE I`).
    - *Header & Footer:* Kotak garis ganda header resmi naskah submission MATICS (ISSN, Vol, DOI, tanggal review) di halaman 1 dengan `\thispagestyle{empty}`, serta running header IEEEtran untuk halaman 2 dan seterusnya. Ejaan `Acknowledgment` dipastikan sesuai pedoman Amerika tanpa huruf 'e'.

- **Migrasi Lingkungan Virtual Python CUDA ke Global (`%USERPROFILE%\.virtualenvs\global-cuda`) (10 September 2026):**
  - **Lokasi Global Default:** Lingkungan virtual CUDA ditempatkan pada direktori global default Windows `%USERPROFILE%\.virtualenvs\global-cuda` (5.404 GB, 47.721 berkas), sepenuhnya independen dari folder proyek mana pun.
  - **Backup Penuh Terverifikasi:** Salinan cadangan 100% utuh tanpa eror tersimpan aman di direktori backup sekunder sebagai restore point sesuai protokol perlindungan data.
  - **Directory Junction NTFS (0 Byte):** Folder lokal `.venv` di dalam proyek dihubungkan via NTFS Directory Junction (`mklink /J`) mengarah langsung ke `%USERPROFILE%\.virtualenvs\global-cuda`, membebaskan kapasitas fisik lokal tanpa merusak kompatibilitas skrip bawaan.
  - **Dukungan Akselerasi Perangkat Keras (Hardware Acceleration):** Terverifikasi aktif dengan PyTorch 2.6.0+cu124 dan XGBoost 3.2.0 memanfaatkan akselerasi GPU NVIDIA GeForce RTX 3050 Laptop GPU (CUDA 12.4).
  - **Resolusi Dependensi Lengkap:** Melengkapi pustaka pendukung yang sebelumnya hilang/korup (`python-dateutil`, `brotli`, `backports.zstd`, `deprecated`, `cycler`, `contourpy`) sehingga seluruh skrip evaluasi (`NB_XGB_PURE.py`, `NB_XGB_MIX_IMPROVED.py`) dan web server Flask (`app.py`, `evaluator.py`, `model_pipeline.py`) dapat berjalan 100% tanpa galat.
  - **Konfigurasi PATH & IDE Interpreter Dinamis (Aman GitHub):**
    - Direktori `%USERPROFILE%\.virtualenvs\global-cuda\Scripts` diposisikan di urutan paling depan variabel lingkungan pengguna (User `PATH`), menggantikan eksekusi bawaan `Python311` (CPU-only).
    - Menetapkan `"python.defaultInterpreterPath": "${workspaceFolder}/.venv/Scripts/python.exe"` pada workspace `.vscode/settings.json`, menjamin kompatibilitas dinamis lintas mesin tanpa mengekspos username lokal ke repository publik.
  - **Pembaruan Script Peluncur Dinamis:** `Jalankan_Aplikasi.bat` dirombak 100% dinamis menggunakan `%~dp0.venv` dan `%USERPROFILE%\.virtualenvs\global-cuda` tanpa ada hardcode path personal.
