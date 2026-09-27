# LAPORAN AUDIT MENYELURUH — Klasifikasi Spam Email (Skripsi)

**Tanggal:** 27 September 2026
**Status:** AUDIT SAJA — **TIDAK ADA SATU PUN FILE YANG DIUBAH**
**Mandat user:** "full audit tapi jangan ada yg di ubah dulu, cukup laporkan apakah ada yg harus di ubah, di improve, di perbaiki dan lainnya... dengan syarat jangan sampai semua skor yg sekarang itu berubah sedikit pun"

---

## ⛔ TEMUAN DARURAT — KEBOBORAN DATA PRIBADI KE PUBLIK

### 🚨 D-1. Dataset email pribadi TERBUKA PUBLIK di GitHub sejak 2 Agustus 2026

| Item | Fakta |
|---|---|
| **Repo** | `https://github.com/Raflyf/Spam-Email` |
| **Visibilitas** | **PUBLIC** (bisa diakses siapa saja tanpa login) — dokumentasi (`DOKUMENTASI_WEB.md:396`) mengklaim "Private" → **KLAIM SALAH** |
| **File bocor** | `data/data_test_berlabel_awal.csv` (3,7 MB) + `data/emails.csv` (8,5 MB) |
| **Terbocor sejak** | 2 Agustus 2026, commit `fix: allow data_test_berlabel_awal.csv to be tracked` |
| **Durasi terbuka** | ~8 minggu (sampai hari ini) |

**Bukti:** file bisa diunduh tanpa autentikasi (HTTP 200, 3.883.288 bytes) dari:
`https://raw.githubusercontent.com/Raflyf/Spam-Email/main/data/data_test_berlabel_awal.csv`

**Isi yang bocor (hasil scan 3,7 MB):**

| Jenis | Jumlah | Contoh nyata |
|---|---|---|
| Sapaan personal dengan nama | **584** | "Hi Rafly Security alert password change", "Dear Rafly We are pleased to inform you..." |
| Nama lengkap | **214** | "Hi Rafly Firmansyah Welcome to Dream Machine", "Hello Rafly Firmansyah Stay logged in on this trusted device" |
| Nama "Rafly" saja | **1.002** | — |
| Institusi disebut | **127** | Universitas Bina Sarana Informatika (8×), UIN Syarif Hidayatullah Jakarta (3×), Universitas Gunadarma, Politeknik Negeri Bandung, UGM, Universitas Brawijaya, Politeknik Ketenagakerjaan |
| Lokasi | **88** | Bandung (37), Jakarta (37), Sukabumi (6), Bogor (4), Depok (2), Cianjur (2) |

**Akar masalah:** `.gitignore` memuat `*.csv` **tetapi** dengan pengecualian eksplisit:
```
*.csv
!data/emails.csv
!data/data_test_berlabel_awal.csv      <-- INI penyebabnya
!data/full_data_test_berlabel_awal.csv
```
Pengecualian ini ditambahkan sengaja (commit 2 Agustus) agar dataset ikut ter-push — tanpa mempertimbangkan bahwa repo bersifat PUBLIK.

**Risiko nyata:**
1. **Privasi pribadi** — email asli (notifikasi login, reset password, konfirmasi akun) memuat nama lengkap, kota domisili, dan daftar layanan yang dipakai.
2. **Data pihak ketiga** — nama mahasiswa lain muncul di notifikasi LinkedIn ("mutual connection Muhammad Fik...", "Nadya...").
3. **Kepatuhan** — UU PDP (UU 27/2022) melarang pemrosesan data pribadi tanpa dasar hukum; publikasi tanpa consent adalah pelanggaran.
4. **Akademik** — data penelitian yang seharusnya anonim kini terindeks mesin pencari & arsip pihak ketiga (GitHub Archive, Software Heritage).

**Rekomendasi (BELUM dilakukan — menunggu keputusan user):**
1. Ubah repo menjadi **Private** (Settings → Danger Zone → Change visibility) — paling cepat, tapi data sudah terlanjur publik & mungkin ter-cache.
2. **Hapus file dari history** dengan `git filter-repo` lalu force-push — wajib karena riwayat Git masih menyimpan file meski dihapus di commit terbaru.
3. **Purge cache GitHub** — hubungi GitHub Support untuk membersihkan cache raw.githubusercontent.
4. **Anonimisasi dataset** sebelum dipublikasikan ulang: ganti "Rafly Firmansyah" → `[NAMA]`, hapus nama institusi/kota, atau publikasikan hanya versi yang sudah di-mask.
5. **Putar ulang (rotate)** kredensial apa pun yang mungkin terekspos di isi email (scan tidak menemukan token/API key/OTP — **bersih**, tapi verifikasi manual tetap disarankan).

**Catatan penting:** audit ini **tidak menyentuh file apa pun**. Semua temuan dari pembacaan remote API + file lokal (read-only).

---

## 0. Ringkasan Eksekutif

| Kategori | Jumlah Temuan |
|---|---|
| **DARURAT** — kebocoran data pribadi ke publik | **1** (D-1) |
| **KRITIS** — berpotensi mengubah/mengancam angka skripsi | 3 |
| **PENTING** — bug nyata yang bisa muncul saat sidang/demo | 4 |
| **PENGUATAN** — meningkatkan kualitas akademik & kredibilitas | 5 |
| **KEBERSIHAN** — kerapian repo & dokumentasi | 4 |

**Kesimpulan:** Pipeline ML inti (skrip `NB_XGB_PURE.py` & `NB_XGB_MIX_IMPROVED.py`) **SUDAH BENAR dan terkunci**. Semua temuan ada di **lapisan web app** (yang mengklaim "100% identik" tapi punya beberapa deviasi kecil) dan **lapisan kebersihan/keamanan**. Angka skripsi saat ini **TIDAK terpengaruh** karena:
1. Model tersimpan (`thresholds.joblib`) sudah punya nilai final `nb=0.51, xgb=0.64` yang cocok dengan BAB 4.
2. Semua threshold hasil eksperimen jatuh **di dalam** irisan kedua range, sehingga deviasi range tidak mengubah angka pada dataset yang dipakai.

---

## 1. TEMUAN KRITIS

### K-1. Klaim "Mode Full = 100% Identik" TIDAK sepenuhnya benar (3 deviasi)

Dokumentasi (`DOKUMENTASI_WEB.md` baris 202-204) mengklaim:
> "Mode Full dengan data_test_berlabel_awal.csv (500+500) = hasil 100% sama dengan NB_XGB_MIX_IMPROVED.py"

**Realitanya ada 3 parameter berbeda:**

| Parameter | Skrip Skripsi (`NB_XGB_MIX_IMPROVED.py`) | Web App (`_shared.py` / `evaluator.py`) | Dampak |
|---|---|---|---|
| **Range threshold** | `np.arange(0.15, 0.85, 0.01)` (baris 236) | `np.arange(0.10, 0.95, 0.01)` (`_shared.py:133`) | Web app bisa memilih threshold di 0.10-0.14 atau 0.85-0.94 yang TIDAK akan pernah dipilih skrip skripsi → angka bisa beda |
| **Char TF-IDF `max_features` (M1)** | `10000` (baris 180) | `10000 if preset=='full'` (`evaluator.py:271`) → **sama untuk full**, tapi `4000` untuk fast | Aman di full; fast memang beda by design |
| **Char TF-IDF `min_df` (M2)** | `min_df=3` (baris 202) | `min_df=3` (`evaluator.py:464`) → **sama** | Aman |

**Catatan penting M2:** `evaluator.py` baris 271 memakai `10000 if preset == 'full'` untuk Metode 1 char TF-IDF, sedangkan skrip M2 memakai `8000`. Untuk Metode 2, `evaluator.py:463` memakai `cfg['tfidf_char_features']` = 8000 saat full → **konsisten**.

**Bukti risiko nyata:** dari `eval_results/NB_XGB_ADAPT_RATIO_EXPERIMENT.csv`, threshold NB pada rasio 10% = **0.81** dan XGB = **0.46**. Kalau ada eksperimen yang menghasilkan threshold > 0.85 atau < 0.15, web app akan memberi angka berbeda dari skrip skripsi.

**Rekomendasi (BELUM dilakukan):** Samakan `_shared.find_best_threshold` dengan range masing-masing metode — atau lebih baik, beri parameter `lo`/`hi` supaya M1 pakai (0.10, 0.95) dan M2 pakai (0.15, 0.85) persis seperti skrip.

---

### K-2. `find_best_threshold` di `_shared.py` adalah SATU fungsi untuk DUA metode yang butuh range berbeda

Skrip skripsi punya **dua definisi terpisah**:
- `NB_XGB_PURE.py:265` → `arange(0.10, 0.95, 0.01)`
- `NB_XGB_MIX_IMPROVED.py:236` → `arange(0.15, 0.85, 0.01)`

Web app menyatukan keduanya jadi satu (`_shared.py:133`) memakai range M1. **Metode 2 di web app memakai range yang salah** (range M1, bukan range M2).

**Dampak:** saat demo sidang, kalau penguji memakai dataset yang optimumnya di luar 0.15-0.85, angka web app tidak akan cocok dengan angka BAB 4.

---

### K-3. Dokumentasi internal saling bertentangan soal jumlah fitur

| Sumber | Klaim |
|---|---|
| `DOKUMENTASI_WEB.md:141` (diagram arsitektur) | "`_shared.py` → 13 structural + **35 keyword**" |
| `DOKUMENTASI_WEB.md:581-583` | "SPAM_KW (**35 kata kunci spam**), HAM_PLATFORMS (20 platform)" |
| `DOKUMENTASI_WEB.md:831` | "M1 (**57 fitur** heuristik, **44 kata kunci**, 10.000 max_features) dan M2 (**51 fitur** heuristik, **38 kata kunci**, 8.000)" |
| **Kode aktual (`_shared.py`)** | `SPAM_KW_M1` = **44 kata** → 13+44 = **57 fitur** ✓ ; `SPAM_KW_M2` = **38 kata** → 13+38 = **51 fitur** ✓ |

**Kode sudah benar** (sesuai baris 831), tapi dokumentasi di baris 141 dan 581-583 **basi** (menyebut 35 keyword, angka lama sebelum pemisahan M1/M2).

**Risiko:** penguji yang membaca dokumentasi akan menemukan angka tidak konsisten dengan kode.

---

## 2. TEMUAN PENTING

### P-1. `model_pipeline.py` (Mode Teks) memakai pipeline M2, tapi dokumentasi menyebut "NB_XGB_MIX_IMPROVED"

`model_pipeline.py:3` menyatakan:
> "Melatih & menyimpan model NB + XGBoost dari NB_XGB_MIX_IMPROVED.py"

Verifikasi kode: `model_pipeline.py` memakai `extra_features_m2`, `ComplementNB(alpha=0.1)`, `ADAPT_FRAC=0.3`, `ADAPT_WEIGHT=8.0` → **benar memakai pipeline M2**. Dokumentasi konsisten di sini.

**TAPI** ada masalah: model ini dilatih ulang dengan **`find_best_threshold` dari `_shared`** (range 0.10-0.95), sehingga threshold tersimpan (0.51, 0.64) **kebetulan** sama dengan skrip. Kalau dilatih ulang dengan seed berbeda atau data berbeda, bisa divergen.

---

### P-2. `predict_single_from_job` memaksa `device='cpu'` tapi tidak mengembalikannya

`evaluator.py:614-618` dan `app.py:760-763`:
```python
xgb_m.set_params(device='cpu')
```
Model yang di-load lalu dipaksa CPU. Ini **benar** untuk prediksi single (menghindari crash CUDA di thread Flask), tapi kalau model yang sama dipakai lagi untuk batch berikutnya, ia tetap di CPU — potensi lambat.

**Catatan:** karena setiap job me-reload model dari disk, ini tidak menimbulkan bug fungsional. Hanya catatan performa.

---

### P-3. `deterministic_histogram` & `max_bin` ada di web app, TIDAK ada di skrip skripsi

| | Skrip Skripsi | Web App |
|---|---|---|
| `max_bin` | tidak diset (default 256) | `128` jika data >10.000, else `256` |
| `deterministic_histogram` | tidak diset | `True` jika `max_bin==256` |

**Untuk dataset skripsi (5.728 + 1.000 = 6.728 ≤ 10.000)**, web app memakai `max_bin=256` + `deterministic_histogram=True`. Skrip skripsi memakai default XGBoost (`max_bin=256`, `deterministic_histogram=False`).

`deterministic_histogram=True` mengubah cara penjumlahan floating-point → **hasil bisa sedikit berbeda** dari skrip skripsi (walaupun biasanya identik karena determinisme justru lebih ketat).

**Risiko:** rendah untuk dataset skripsi (terbukti threshold tersimpan cocok), tapi klaim "100% identik" secara teknis tidak akurat.

---

### P-4. XSS (Cross-Site Scripting) di frontend — nama file & catatan user tidak di-escape

**Lokasi rentan:**

| File:Baris | Kode | Risiko |
|---|---|---|
| `mode_csv.js:153` | `el.innerHTML = '...' + f.name + ' (...)'` | Nama file CSV user langsung ke innerHTML |
| `history.js:260` | `${r.label_name ? ' — ' + r.label_name : ''}` | `label_name` dari input user (max 100 char) |
| `history.js:263` | `"${r.note}"` | Catatan user (max 300 char) |
| `history.js:305, 331` | `${r.label_name ...}` | Sama, di modal perbandingan |
| `history.js:707` | `title="${h.note}"` | Attribute injection |

**Konteks risiko:** web app dijalankan **localhost** dan bisa diakses lewat **hotspot/WiFi bersama** (mode demo sidang). Kalau penguji lain membuka, celah ini bisa dieksploitasi.

**Sudah ada mitigasi parsial:** `history.js:687-691` memakai `escapeHtml()` untuk nama dataset. Tapi **tidak konsisten** — `label_name` dan `note` tidak di-escape.

**Catatan:** `mode_csv.js` dan `mode_text.js` **tidak mengimpor/memakai `escapeHtml` sama sekali** (0 kemunculan).

---

## 3. TEMUAN PENGUATAN (meningkatkan kualitas akademik)

### G-1. Metodologi: threshold di-tuning pada validation set — sudah benar, tapi tidak didokumentasikan sebagai kekuatan

Kedua skrip sudah memakai pola yang **benar secara akademik**:
```
Train (85%) → Validation (15%) → Test (terpisah, tidak tersentuh)
```
Threshold dicari dari **validation**, lalu diterapkan ke **test** tanpa tuning ulang. Ini menghindari *data leakage* dan **layak ditonjolkan di BAB 3/4** sebagai bukti metodologi yang ketat.

**Bukti kode:** `NB_XGB_PURE.py:208-212` (komentar "FIX: Validation split untuk threshold tuning (BUKAN test set)").

### G-2. Domain Adaptation tanpa data leakage — sudah benar

`NB_XGB_MIX_IMPROVED.py:81-85`:
```python
df_adapt, df_test_final = train_test_split(
    df_test, train_size=ADAPT_FRAC, random_state=42, stratify=df_test['Spam/Ham']
)
```
Data adaptasi (30%) **terpisah** dari data uji final (70%) — stratified. Ini benar dan mencegah kebocoran.

### G-3. Instance weighting 8× pada NB juga diterapkan — konsisten

`NB_XGB_MIX_IMPROVED.py:251`: `nb_model.fit(..., sample_weight=sw_tr)`. Banyak penelitian hanya memberi bobot ke XGBoost; di sini NB juga dapat bobot adaptasi → **konsisten dan bisa dipertanggungjawabkan**.

### G-4. `random_state=42` di semua tahap — reproducible

Semua `sample()`, `train_test_split()`, dan model memakai `random_state=42`. Hasil **reproducible** — nilai plus untuk skripsi.

### G-5. Ada skrip eksperimen rasio adaptasi (10/20/30/40%) — memperkuat justifikasi pemilihan 30%

`NB_XGB_ADAPT_RATIO_EXPERIMENT.py` + hasilnya di `eval_results/NB_XGB_ADAPT_RATIO_EXPERIMENT.csv` menunjukkan 30% dipilih berdasarkan **data**, bukan asumsi. Ini **kekuatan akademik** yang bisa ditonjolkan.

---

## 4. TEMUAN KEBERSIHAN

### B-1. Git repo ada di REMOTE — folder lokal tidak punya `.git`

```
fatal: not a git repository (or any of the parent directories): .git
```

**DIPERBARUI setelah user memberi URL repo:** repo ada di `https://github.com/Raflyf/Spam-Email`.

| Fakta | Nilai |
|---|---|
| Visibilitas | **PUBLIC** (dokumentasi klaim "Private" → salah, lihat D-1) |
| Default branch | `main` |
| Commit terakhir | 2 Agustus 2026 (`fix: allow data_test_berlabel_awal.csv to be tracked`) |
| Ukuran repo | 45.475 KB |
| Isi root | `.gitignore`, `Jalankan_Aplikasi.bat`, `README.md`, `data/`, `docs/`, `grafik_skripsi/`, `ml_scripts/`, `models/`, `scratch/`, `web_app/` |

**Masalah:** folder lokal **TIDAK punya `.git`** → tidak ada koneksi ke remote, tidak bisa `git pull`/`push`, dan tidak ada restore point lokal.

**Isi `push.log` (lokal, 20 Juli) tidak relevan** — log itu milik repo LAIN (`turnitin-clone`, branch `engine-audit-fixes`), bukan Spam-Email. Kemungkinan file ini tersalin dari proyek lain.

**Risiko:**
1. Tidak ada restore point — jika file rusak saat sidang, tidak ada versi yang bisa dipulihkan.
2. Perubahan lokal tidak ter-backup ke remote.
3. `CLAUDE.md:85` mewajibkan commit+push, tapi tidak bisa dijalankan.

**Rekomendasi (belum dilakukan):**
- `git init` + `git remote add origin https://github.com/Raflyf/Spam-Email.git` + `git fetch` + `git reset --hard origin/main` untuk menyambung kembali ke remote (hati-hati: cek dulu apakah ada file lokal yang belum ada di remote).
- ATAU clone ulang ke folder baru lalu salin file lokal yang belum ada di remote.

**Catatan:** `.gitignore` di remote **sudah benar** (mengabaikan `.venv/`, `__pycache__/`, `*.log`, `uploads/`, `CLAUDE.md`, `skills-lock.json`, `.env`) — kecuali 3 baris pengecualian CSV yang jadi akar D-1.

### B-2. `.venv` adalah symlink ke venv bersama

```
.venv -> /c/Users/RaflyF/.virtualenvs/global-cuda
```
`Jalankan_Aplikasi.bat` mendeteksi `.venv\Scripts\python.exe` → **akan menemukannya** (symlink tembus). Tapi kalau repo di-clone ke laptop lain, `.venv` tidak ikut → `Jalankan_Aplikasi.bat` akan membuat venv baru dan install `requirements.txt`. **Perlu verifikasi** bahwa `requirements.txt` lengkap (lihat B-3).

### B-3. `requirements.txt` belum diverifikasi

Belum dicek apakah semua dependensi tercantum. `app.py` memakai: `flask`, `flask_compress`, `flask_limiter`, `waitress`, `werkzeug`, `pandas`, `numpy`, `scikit-learn`, `xgboost`, `scipy`, `joblib`, `matplotlib`, `seaborn`.

### B-4. Banyak file non-kode di root

Root berisi file campuran: `Cetak Catatan Sidang.pdf`, `Rafly FIrmansyah - Skripsi_Fix.docx/pdf`, `template-0(2).docx`, `TEMPLETE JURNAL BETRIK baru (2).docx`, `jurnal_overleaf.tex`, `jurnal_betrik_overleaf.tex`, `header_betrik.png`, `skills-lock.json`.

**Catatan:** `CLAUDE.md:87` melarang commit `.pdf`, tapi tidak melarang `.docx`/`.tex`/`.png`. Ini bukan bug — hanya catatan kebersihan (sebagian mungkin sengaja ada untuk penulisan).

---

## 5. YANG SUDAH BENAR (jangan diubah)

| Aspek | Status | Bukti |
|---|---|---|
| Pemisahan fitur M1 vs M2 | ✅ BENAR | `_shared.py`: `extra_features_m1` (57 fitur) & `extra_features_m2` (51 fitur) terpisah; `CLAUDE.md:831` melarang menyatukan |
| Kata kunci spam M1/M2 | ✅ IDENTIK dengan skrip | Diverifikasi program: 44 & 38 kata, cocok 100% |
| HAM_PLATFORMS | ✅ IDENTIK | 20 platform, sama di `_shared` & kedua skrip |
| `preprocess()` | ✅ IDENTIK | Alur 6-langkah sama persis di `_shared`, skrip M1, skrip M2 |
| Threshold tuning di validation | ✅ BENAR | Tidak ada data leakage |
| Domain adaptation split | ✅ BENAR | Stratified, terpisah dari test final |
| NB alpha M1 | ✅ COCOK | Skrip 0.05 = evaluator 0.05 |
| NB alpha M2 | ✅ COCOK | Skrip 0.1 = evaluator 0.1 |
| NB sample_weight M1 | ✅ COCOK | Keduanya pakai `np.where(y_tr==1, class_ratio, 1.0)` |
| XGB hyperparameter M1 (full) | ✅ COCOK | 2000/0.03/7/0.8/0.7/gamma 0.3/alpha 0.05/lambda 1.0/mcw 3/es 60 |
| XGB hyperparameter M2 (full) | ✅ COCOK | 3000/0.02/6/0.75/0.6/gamma 0.5/alpha 0.1/lambda 2.0/mcw 5/es 80 |
| Model tersimpan (`thresholds.joblib`) | ✅ COCOK dengan BAB 4 | `nb=0.51`, `xgb=0.64` persis hasil skripsi |
| Angka BAB 4 | ✅ COCOK dengan `eval_results/*.csv` | NB M2 77%, XGB M2 93%, CM TN=333/FP=17/FN=32/TP=318 |
| Antisipasi OOM VRAM | ✅ BAIK | Fallback bertingkat 256→128→64→CPU |
| Subprocess untuk CUDA | ✅ BENAR | XGBoost CUDA tidak bisa dari Flask thread di Windows |
| Anti path traversal | ✅ ADA | `is_valid_uuid()` di semua endpoint ber-`job_id` |
| Rate limiting | ✅ ADA | Flask-Limiter, 30/menit predict, 10/menit evaluate |
| Security headers | ✅ ADA | nosniff, SAMEORIGIN, X-XSS-Protection |
| Zombie process cleanup | ✅ ADA | `proc.wait(timeout=1)`, `finally` block |
| Memory leak prevention | ✅ ADA | `del jobs[job_id]`, `beforeunload` cleanup Chart.js |
| Reduced motion (WCAG) | ✅ ADA | `@media (prefers-reduced-motion: reduce)` |
| Keyboard navigation | ✅ ADA | `:focus-visible`, `tabindex` di header tabel |

---

## 6. RINGKASAN REKOMENDASI (prioritas)

### Kalau ingin MENGUBAH (dengan risiko skor tetap aman):

| Prioritas | Aksi | Risiko terhadap skor |
|---|---|---|
| **1** | Samakan range threshold `_shared.find_best_threshold` dengan masing-masing skrip (M1: 0.10-0.95, M2: 0.15-0.85) | **NOL** untuk dataset skripsi (threshold 0.51/0.64 di dalam kedua range). Model tersimpan TIDAK dilatih ulang. |
| **2** | Tambahkan `escapeHtml()` di `mode_csv.js:153` (nama file), `history.js:260/263/305/331/707` (label_name, note) | NOL (perubahan UI saja) |
| **3** | Perbaiki dokumentasi basi: `DOKUMENTASI_WEB.md:141` dan `581-583` (35 keyword → 44/38 sesuai M1/M2) | NOL (dokumen saja) |
| **4** | Inisialisasi Git + push ke repo `Spam-Email` | NOL (backup saja) |
| **5** | Verifikasi `requirements.txt` lengkap | NOL |

### Kalau memilih TIDAK MENGUBAH apa pun:

**Aman.** Angka skripsi saat ini **valid dan dapat dipertanggungjawabkan**:
- Model tersimpan sudah final dan cocok BAB 4
- Deviasi range threshold tidak berdampak pada dataset yang dipakai
- XSS hanya berisiko kalau diakses publik (localhost/hotspot lokal = risiko rendah)
- Dokumentasi basi hanya masalah kosmetik

**Yang perlu disiapkan sebelum sidang:** hafalkan 3 deviasi di K-1 supaya bisa dijawab jujur kalau penguji bertanya "apakah web app benar-benar identik dengan skrip?"

---

## 7. LAMPIRAN — Metode Audit

| Langkah | Alat | Hasil |
|---|---|---|
| Baca dokumentasi | `read_file` | `CLAUDE.md`, `README.md`, `DOKUMENTASI_MODEL.md`, `DOKUMENTASI_WEB.md` |
| Baca kode ML inti | `read_file` | `NB_XGB_PURE.py` (501 baris), `NB_XGB_MIX_IMPROVED.py` (565 baris) |
| Baca kode web | `read_file` | `app.py` (1080), `evaluator.py` (695), `model_pipeline.py` (368), `_shared.py` (138), `run_eval_worker.py` (166) |
| Bandingkan parameter | `grep` + `diff` | 3 deviasi ditemukan (K-1) |
| Verifikasi konstanta | Python langsung | SPAM_KW M1=44 ✓, M2=38 ✓, HAM=20 ✓ |
| Verifikasi threshold model | `joblib.load` | nb=0.51, xgb=0.64 — cocok BAB 4 ✓ |
| Cek riwayat & hasil | `cat` CSV + JSON | Angka cocok dengan BAB 4 ✓ |
| Audit keamanan | `grep` | 1 celah XSS konsisten (P-4), path traversal sudah ditangani ✓ |
| Cek Git | `git status` | Tidak ada repo (B-1) |

**Tidak ada file yang dimodifikasi.** Audit ini murni baca (`read_file`, `grep`, `wc`, `cat`, `joblib.load`).
