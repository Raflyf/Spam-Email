# Audit Penuh Proyek Skripsi Spam Email — 2026-12-14

> **Status publikasi.** Artikel dan naskah sudah terbit; audit ini tidak
> mengubahnya. Semua temuan bersifat pasca-terbit dan hanya memengaruhi kode,
> test, serta dokumentasi repo.
>
> **Status audit:** baseline read-only. Hasil uji langsung (ablasi GPU,
> dekomposisi kebocoran, validasi eksternal) dan seluruh perbaikan kode ada di
> [`docs/AUDIT_V2_2026-12-14.md`](AUDIT_V2_2026-12-14.md). Bila keduanya berbeda,
> dokumen v2 yang berlaku karena berbasis eksekusi.

Mode: **report-first, read-only**. Tidak ada file sumber yang diubah. Angka terpublikasi
skripsi (CSV di `eval_results/`, grafik di `grafik_skripsi/`, model di
`models/webapp_models/`) dianggap **beku**; setiap rekomendasi diberi kolom
risiko-terhadap-angka-terpublikasi.

Root yang diaudit: `D:\code\project\skripsi_spam\Code_Spam_Email\` (+ folder kakak
`DATA\` hanya untuk cek provenance/hygiene).

## Ringkasan eksekutif

Mesin ML-nya bekerja dan angka CSV konsisten internal, tetapi **klaim utama
"domain adaptation menaikkan XGBoost 48,2% → 93%" tidak dapat dipertahankan
sebagaimana dirumuskan**, karena tiga hal sekaligus:

1. **Kebocoran duplikat adapt↔test (CRITICAL, AKTIF).** 112 dari 700 baris test
   final Metode 2 adalah teks yang persis sama dengan data adaptasi yang
   dilatihkan (bobot 8×). 93% adalah estimasi optimistis.
2. **Konfounding Metode 1 vs Metode 2 (CRITICAL, AKTIF).** Metode 2 bukan
   "Metode 1 + adaptasi". Sedikitnya 5 hal berubah sekaligus (hyperparameter
   XGB, alpha NB + skema weighting NB, parameter TF-IDF char, daftar keyword,
   rentang pencarian threshold), dan set test berbeda ukuran (1.000 vs 700).
   Kenaikan performa tidak bisa diatribusikan ke adaptasi saja.
3. **Metode 1 tanpa skill sama sekali di domain target.** XGBoost M1 48,2%
   (κ = −0,036, MCC = −0,036) berada di bawah baseline majority 50% pada test
   seimbang; NB M1 κ = 0,030. Narasi "rendah karena domain gap" menyembunyikan
   fakta bahwa model sumber pada dasarnya menebak acak di domain target.

Tidak satu pun temuan ini membatalkan kelulusan; ketiganya adalah alasan untuk
menerbitkan **versi 2 terkoreksi** di samping angka lama (bukan menimpa), dengan
protokol group-split yang dijelaskan di §6.

**Verdict migrasi: JANGAN migrasi training ke Rust/TypeScript.** Pertahankan
Python/scikit-learn/XGBoost sebagai engine riset; bila perlu, migrasi hanya
lapisan inferensi (ekspor ONNX / weights) dengan gerbang parity test. Alasan
terukur di §5.

---

## 1. Peta cakupan (semua file ter-account)

| Area | File | Status audit |
|---|---|---|
| Script skripsi (beku) | `ml_scripts/NB_XGB_PURE.py` (501 baris), `NB_XGB_MIX_IMPROVED.py` (565), `NB_XGB_ADAPT_RATIO_EXPERIMENT.py` (471) | Dibaca penuh |
| Web backend | `web_app/app.py` (1.080), `evaluator.py` (695), `model_pipeline.py` (368), `_shared.py` (138), `run_eval_worker.py` (166) | Dibaca penuh (app.py: rute + serve + monitor) |
| Frontend | `templates/index.html`, `static/js/{utils,mode_text,mode_csv,history}.js`, `style.css` | Sink `innerHTML` + snippet kunci; CSS tidak diaudit per-baris |
| Hasil terpublikasi | `eval_results/*.csv` (3), `models/webapp_models/*.joblib` (6), `web_app/saved_models/*.joblib` (2), `grafik_skripsi/*.png` (15) | CSV dihitung ulang; artifact threshold dimuat; PNG via nama file + caption .tex |
| Data | `data/emails.csv` (5.728 baris), `data/data_test_berlabel_awal.csv` (2.500) | Forensik penuh terprogram (duplikat, overlap, label, bahasa) |
| Folder kakak | `DATA/` (~179 MB: `enron_spam_data.csv`, `emails.csv` versi word-matrix 5.172×3.002, `DATA EMAIL/data_test_pribadi.csv` 10.705 baris HTML mentah, `full_data_test_berlabel_awal.csv` 3.314 baris, `data_test_siap_uji.csv`) | Cek hash/overlap/provenance |
| Dokumen | `CLAUDE.md`, `docs/DOKUMENTASI_MODEL.md`, `README.md`, `Jalankan_Aplikasi.bat`, `docs/architecture.md`, `jurnal_betrik_overleaf.tex` | Dibaca; `DOKUMENTASI.md` (81 KB) & `docs/DOKUMENTASI_WEB.md` (76 KB) **tidak dibaca penuh** — celah coverage dinyatakan eksplisit |
| Naskah skripsi | `Rafly FIrmansyah - Skripsi_Fix.docx/.pdf`, template jurnal, `Cetak Catatan Sidang.pdf`, `reports/`, `uploads/` (6 PDF) | Tidak dibaca isi; diasumsikan konsisten dengan jurnal_betrik_overleaf.tex |
| Repo | GitHub `Raflyf/Spam-Email` (remote), 52 file tracked | `ls-files` + scan histori nama file; remote **tidak di-fetch**, histori GitHub tidak terverifikasi dari sini |

Tidak ada direktori test sama sekali (`tests/` tidak ada, 0 test ter-commit).

---

## 2. Verifikasi angka terpublikasi (dihitung ulang dari confusion matrix)

Sumber: `eval_results/NB_XGB_PURE.csv`, `eval_results/NB_XGB_MIX_IMPROVED.csv`.
Semua sel CSV direproduksi persis dari TN/FP/FN/TP (konsisten internal: YA).

| Sel | n | Akurasi | Wilson 95% | Cohen κ | MCC | Spam P / R / F1 | Status |
|---|---|---|---|---|---|---|---|
| M1 NB (thr 0,42) | 1.000 | 51,50% | [48,40; 54,59] | 0,030 | 0,046 | 50,85 / 89,60 / 64,88 | ≈ peluang |
| M1 XGB (thr 0,73) | 1.000 | 48,20% | [45,12; 51,30] | −0,036 | −0,036 | 48,45 / 56,20 / 52,04 | di bawah majority 50% (CI memuat 50%) |
| M2 NB (thr 0,51) | 700 | 77,00% | [73,74; 79,97] | 0,540 | 0,582 | 69,65 / 95,71 / 80,63 | naik, FP≫FN |
| M2 XGB (thr 0,64) | 700 | 93,00% | [90,87; 94,66] | 0,860 | 0,861 | 94,93 / 90,86 / 92,85 | naik (lihat Critical-1) |

Catatan perhitungan:

- Akurasi, presisi/recall/F1 weighted di CSV **benar** terhadap CM masing-masing.
- Pada test seimbang (support kelas sama), **weighted recall ≡ akurasi** secara
  matematis — dua kolom itu bukan bukti independen.
- Artifact `models/webapp_models/thresholds.joblib` = `{'nb': 0.51…, 'xgb': 0.64…}`
  — cocok dengan CSV M2. Bagus.
- Caption threshold di `jurnal_betrik_overleaf.tex` (0,42 / 0,73 / 0,51 / 0,64)
  cocok dengan CSV. `docs/DOKUMENTASI_MODEL.md:30-31` **tidak cocok**: tertulis
  NB M1 "≈0,66", XGB M1 "≈0,59", presisi XGB "47,87%" (itu nilai F1 di CSV;
  presisinya 48,15%). Dokumen model membawa angka dari run lain yang tidak
  teridentifikasi.

---

## 3. Temuan CRITICAL

### C-1. Duplikat persis adapt↔test menggelembungkan Metode 2 — AKTIF

Bukti (dieksekusi, meniru persis sampling beku `random_state=42`):
`NB_XGB_MIX_IMPROVED.py:64-85` mengambil 500 ham + 500 spam dari pool 2.500,
lalu `train_test_split(..., train_size=0.3, stratify)` membagi per **baris**.

- Pool target: 2.500 baris, hanya 2.095 teks unik (normalisasi trim+lowercase);
  170 grup duplikat, 575 baris berada dalam grup duplikat, grup terbesar 34 baris.
- Di dalam sampel beku 1.000: 182 baris duplikat.
- **112 dari 700 baris test final M2 (16,0%) teksnya persis muncul di training
  adaptasi** (40 teks unik; adaptasi menampungnya dengan bobot 8×):
  99 baris ham + 13 baris spam. Prefix-80-karakter yang beririsan: 56 teks unik.
- Sisi ham paling parah: 99/350 ham test adalah salinan persis training ham.
  Ini menjelaskan sebagian FP XGB yang sangat rendah (17) — model menghafal.
- Kolam sumber juga duplikat: `emails.csv` 33 duplikat mentah / 231 setelah
  preprocessing, terbagi acak antara train85/val15 (kebocoran val ringan).

Narasi skripsi (tex:189) menyebut test M2 "data uji akhir" yang murni — secara
baris memang disjoint, secara konten tidak. **Angka 93% tidak bisa dikutip
sebagai performa generalisasi** tanpa kualifikasi. Perbaikan sah satu-satunya:
dedup + group-split, lalu terbitkan sebagai estimasi v2 (lihat §6). Berapa
angka jujurnya? Tidak diketahui dari audit ini — perlu rerun di salinan sandbox
(script beku tidak boleh ditimpa). Batas atas inflasi: 112 baris ≈ 16 poin persen
dari test; efek sebenarnya lebih kecil, tetapi arah biasnya pasti ke atas.

Risiko menyentuh angka beku: **tidak ada** bila v2 ditulis sebagai file baru;
**total** bila script/CSV lama ditimpa.

### C-2. Metode 1 vs Metode 2 berubah di ≥5 variabel — AKTIF

Tabel paritas parameter (dibaca dari kedua script beku):

| Knob | M1 `NB_XGB_PURE.py` | M2 `NB_XGB_MIX_IMPROVED.py` | Lokasi |
|---|---|---|---|
| Adaptasi + bobot 8× | tidak ada | ya | MIX:77-94 |
| TF-IDF char | 10.000 feat, min_df=2 (L179-186) | 8.000 feat, min_df=3 (L200-203) | |
| Fitur keyword | 44 entri incl. frasa `"buy now"`, `"this is not spam"` (L110-120) → total 57 | 35 entri, frasa dibuang, `"risk"` masuk, `"security"` keluar (L132-140) → total 51 | |
| NB alpha | 0,05 (L226) | 0,10 (L250) | |
| NB sample_weight | class-ratio saja (L223-227) | adapt 8× saja, tanpa class-balance (L94,251) | |
| XGB untuk NB/XGB sama sekali | 2000/0,03/d7/sub.8/col.7/γ.3/α.05/λ1/mcw3/es60, **tanpa** sample_weight (L233-255) | 3000/0,02/d6/sub.75/col.6/γ.5/α.1/λ2/mcw5/es80, **dengan** sample_weight adapt (L261-285) | |
| Rentang threshold | 0,10–0,95 (L265) | 0,15–0,85 (L236) | |
| Ukuran test | 1.000 | 700 (subset dari 1.000 yang sama) | |

Atribusi "adaptasi → +44,8 poin" secara metodologis tidak sah: efek
hyperparameter, fitur, dan weighting tercampur. Desain yang benar adalah
ablasi satu-faktor dari konfigurasi M1 (§6). Naskah memperparah: tex:240
menyajikan konfigurasi XGB M2 (3000/0,02/es80) sebagai konfigurasi umum, dan
tex:242 menulis rentang threshold "0,10 hingga 0,95" — keduanya tidak berlaku
untuk run M2 yang membekukan rentang 0,15–0,85.

Risiko menyentuh angka beku: nol untuk menulis ulang narasi/errata; rerun
ablasi wajib file baru.

### C-3. "Concept drift" tidak pernah didemonstrasikan — AKTIF (klaim)

`docs/DOKUMENTASI_MODEL.md:7` sudah mengakui istilahnya covariate shift. Lebih
dalam: **tidak ada sumbu waktu** di kedua dataset beku (tidak ada kolom tanggal
di `emails.csv` maupun `data_test_berlabel_awal.csv`), tidak ada deteksi drift
(PSI/KL/MMD) yang dihitung di mana pun. Yang terukur adalah **pergeseran domain
lintas-seksi** (sumber Kaggle vs target pribadi, satu titik waktu). Klaim
"mengatasi concept drift" (judul dokumen model:5) melebihi bukti. Perbaikan:
ganti istilah menjadi domain shift/covariate shift, hitung PSI distribusi token
dan kosakata tumpang-tindih sebagai bukti kuantitatif di v2.

---

## 4. Temuan HIGH

### H-1. Threshold dituning di domain sumber, dipakai di domain target — AKTIF
`find_best_threshold` memakai weighted-F1 atas validation 15% yang didominasi
domain sumber (M2: val ≈ 859 sumber + ≈45 adaptasi, tak berbobot dalam F1).
Threshold optimal sumber tidak optimal target — terlihat pada M1 NB
(TN=67, FP=433: model memprediksi spam 896/1.000 kali). Objective weighted-F1
juga menyembunyikan asimetri biaya FP vs FN: di M2 NB, FP=146 vs FN=15
(ham recall 58,29%) — untuk filter email pribadi, FP (email sah masuk spam)
umumnya lebih mahal daripada FN, tetapi tidak ada analisis biaya/Fβ di naskah.

### H-2. "Identik skrip skripsi" pada webapp tidak terbukti — AKTIF (terbatas)
Dokumen model:24 mengklaim pipeline web identik. Kenyataannya:
- `_shared.py:133` (berlaku untuk text-mode `model_pipeline.py` **dan**
  mode CSV `evaluator.py`) memakai rentang 0,10–0,95 untuk kedua metode;
  script beku M2 memakai 0,15–0,85. Saat ini laten (threshold terbit
  0,51/0,64 berada di irisan kedua rentang), aktif begitu optimum val
  jatuh di luar [0,15; 0,85] pada data lain.
- `evaluator.py:310-350, 499-542` menambah `max_bin` adaptif,
  `deterministic_histogram`, dan fallback VRAM→CPU yang tidak ada di script
  beku, tanpa mencatat konfigurasi aktual ke result JSON.
- Bukti empiris: entri histori 50% (`experiment_history.json`) XGB M1
  CM = 184/316/202/298 vs beku 201/299/219/281 — akurasi sama (48,2%) secara
  kebetulan, prediksi berbeda. Klaim "identik" gugur; klaim jujur: "ekivalen
  ± nondeterminisme CUDA dan fallback".
- `model_pipeline.py:197-246` tidak pernah me-refit ke 100% data setelah
  threshold ditemukan; model web yang melayani user dilatih hanya pada 85%.
  Untuk skripsi itu benar; untuk produk itu suboptimal.

### H-3. Eksperimen rasio adaptasi membandingkan test yang berbeda — AKTIF
`NB_XGB_ADAPT_RATIO_EXPERIMENT.py:150-162`: rasio 10/20/30/40% menghasilkan
test 900/800/700/600 baris. Akurasi antar-rasio tidak sebanding langsung.
30% dipilih padahal 40% mencetak 93,50% > 93,00% (selisih dalam noise:
Wilson ±≈3 poin pada n=600–700). Angka "50% → 93%" di
`DOKUMENTASI_MODEL.md:48` tidak ada di CSV rasio (hanya sampai 40%); ia berasal
dari histori web — jejak provenance-nya lemah. Tidak ada uji signifikansi
(McNemar/bootstrap) di seluruh naskah; satu seed (42) untuk semua klaim.

### H-4. Provenance & pelabelan target pribadi tidak reproducible — AKTIF
- Folder kakak: `DATA EMAIL/data_test_pribadi.csv` = 10.705 baris Subject/Body
  **HTML mentah, Label seluruhnya NaN**; `full_data_test_berlabel_awal.csv` =
  3.314 baris berlabel (503 ham / 2.811 spam); pool beku 2.500 adalah subsetnya.
  **Tidak ada script** di repo yang mengubah HTML mentah → CSV berlabel
  (grep `BeautifulSoup|Subject|data_test_pribadi` di *.py = 0 temuan). Rantai
  deteksi HTML→teks→label 3.314 baris tidak dapat direproduksi dari repo.
- Pelabelan dilakukan peneliti sendiri (tex:183) tanpa protokol tertulis,
  tanpa penilai kedua / Cohen's κ antar-penilai, tanpa definisi operasional
  spam vs ham vs phishing/newsletter sah. Pool 85% spam juga tidak lazim untuk
  "kotak masuk pribadi" murni (tex:183) — kemungkinan augmentasi dari sumber
  publik; tidak ada dokumentasi komposisinya.
- Kolom Subject **dibuang** di CSV beku (hanya `Text`): fitur paling prediktif
  untuk spam hilang sebelum pemodelan. (Payload HTML mentah masih ada di
  folder kakak, sehingga pemulihan subject masih mungkin di v2.)
- 814 baris berlabel di file lengkap tidak pernah dipakai eksperimen beku
  (811 spam, 3 ham) — calon test eksternal tak tersentuh untuk sisi spam.

### H-5. Paparan publik tanpa autentikasi — AKTIF bila ngrok aktif
`app.py:1024-1072`: server bind `0.0.0.0:5000` **dan** tunnel ngrok publik
dinyalakan otomatis. Semua rute tanpa auth: `/evaluate` (upload hingga 100 MB,
`app.py:40`), `/history/clear`, `/job/<id>/cancel`, `/predict_job`. Tiap
`/evaluate` men-spawn training CUDA tanpa kunci single-flight — dua job penuh
bersamaan berebut VRAM RTX 3050 (fallback ada, tetapi numerik berubah senyap,
H-2). Limiter memakai storage `memory://` (`app.py:48`) — reset tiap restart.
Untuk demo lokal sekali pakai ini risiko sedang; untuk tunnel yang dibiarkan
terbuka, ini server training publik tanpa pagar. Kesalahan juga bocor:
`predict_job` mengembalikan `traceback` ekor 300 char (`app.py:768`),
`/predict` mengembalikan `str(e)` mentah (`app.py:588`).

### H-6. Tiga permukaan keputusan yang tidak konsisten (mode teks) — AKTIF
`model_pipeline.py:309-359`: `rekomendasi` mengikuti XGBoost; `consensus`
memakai aturan OR (salah satu spam → spam); keduanya disajikan berdampingan.
`confidence` dihitung dari |proba − threshold| atas proba yang tidak
terkalibrasi (XGB dengan `scale_pos_weight`≈4,7 + bobot adaptasi 8×;
ComplementNB yang probanya memang ekstrem). Label "Tinggi/Sedang/Rendah"
adalah dekorasi, bukan kalibrasi.

---

## 5. Temuan MEDIUM

1. **TF-IDF di-fit sebelum split validasi** (`NB_XGB_PURE.py:176,188` sebelum
   :209; MIX :197,204 sebelum :224; sama di `evaluator.py`). Kosakata/IDF/
   `max_features` melihat 15% val. Bukan kebocoran test, tetapi val (untuk
   threshold + early stopping) optimistis secara struktural.
2. **Fitur HTML mati.** Kedua dataset beku mengandung 0 tag HTML (regex
   `<[^>]+>` = 0/5.728 dan 0/2.500), sehingga fitur `html_tags` konstan 0 saat
   training. Ia hanya "menyala" untuk teks HTML mentah di webapp — di luar
   distribusi training.
3. **Daftar keyword & platform dibuat tangan tanpa asal-usul terdokumentasi**
   (`HAM_PLATFORMS`, `SPAM_KW`, `_shared.py:9-41`). Jika daftar diturunkan dari
   inspeksi data test, ada kebocoran manusia; jika dari literatur/train,
   dokumentasikan. Tak ada ablasi fitur heuristik terhadap TF-IDF murni.
4. **Weighting majemuk tak terurai.** XGB M2 menerima sekaligus
   `scale_pos_weight` (≈4,73) **dan** `sample_weight` adaptasi 8×
   (`NB_XGB_MIX_IMPROVED.py:265,282`); bobot efektif kelas×domain tidak pernah
   ditulis. NB M1 dibobot class-ratio, NB M2 tidak (C-2).
5. **Prevalensi artifisial 50%.** Balancing "untuk mencegah bias evaluasi"
   (tex:183) justru mengganti prevalensi deployment dengan 50%. Presisi pada
   prevalensi 50% tidak terangkut ke prevalensi nyata mana pun; laporkan
   kurva presisi-vs-prevalensi atau metrik bebas prevalensi (PR-AUC pada
   prevalensi alami pool 85% spam pun sama artifisialnya — akui keterbatasannya).
6. **`on_bad_lines='skip'` membuang baris CSV senyap** di
   `run_eval_worker.py:53,84` dan `model_pipeline.py:135,139`: upload rusak
   sebagian dilaporkan sebagai sukses dengan n lebih kecil.
7. **`normalize_labels` jalur numerik ganda** (`evaluator.py:198-204`):
   label {−1,1} atau 3 kelas dipetakan min→0, max→1, sisanya ke 0 — korupsi
   label senyap di mode CSV custom.
8. **Chard diperlakukan tidak setara antar tulisan.** `DOKUMENTASI_MODEL.md:79,110`
   menyajikan char 8.000/min_df=3 dan total 28.051 fitur seolah berlaku umum;
   itu konfigurasi M2 saja (M1: 10.000/min_df=2, total 30.057). Struktur folder
   di dokumen yang sama (:183-192) masih menaruh script di root — kini di
   `ml_scripts/`, dan path relatif `'data/...'` script beku menuntut cwd=root,
   bertentangan dengan instruksi menjalankan dari lokasi script (:170-174).
9. **Grafik perbandingan M1-vs-M2 meng-hardcode angka M1**
   (`NB_XGB_MIX_IMPROVED.py:514-515`: 51,50 / 48,20). Rerun dengan data/seed lain
   akan mencetak grafik yang berbohong.
10. **Bug kosmetik produksi:** `NB_XGB_MIX_IMPROVED.py:321-322` mencetak
    `{cm[0][0]}` literal (kurang prefix `f`) — bukti copy-drift antar script.
11. **Heartbeat 10 detik membatalkan job** (`app.py:330-340`): tab browser
    tertidur/throttled saat training 4 menit berjalan dapat membunuh job sah.
12. **`stderr` worker adalah PIPE yang tak pernah dikuras** (`app.py:699`):
    >64 KB output stderr berpotensi deadlock; saat ini tertahan karena
    warning di-suppress.

## 6. Temuan LOW / higiene

- Dependensi tak terpakai: `sentence-transformers` (menarik torch — raksasa)
  dan `markitdown==0.1.6` di `requirements.txt:15-16` — **nol import** di kode.
  Semua versi berupa rentang `>=` tanpa lockfile: drift scikit-learn/XGBoost
  mengubah tie-breaking vocab TF-IDF dan histogram XGB → angka bergerak.
- Probe GPU `np.random` tanpa seed di 4 file — hanya kosmetik/nondeterminisme probe.
- Nilai threshold float artefak (`0.5100000000000003`) tercetak apa adanya di CSV rasio.
- Header keamanan minim: tidak ada CSP, `X-XSS-Protection` deprecated (`app.py:70`);
  `SEND_FILE_MAX_AGE_DEFAULT` 1 tahun (`app.py:41`) bertentangan dengan
  `Cache-Control: no-cache` untuk static (:71-74).
- Sink `toast.innerHTML = msg` (`static/js/history.js:928`) adalah satu-satunya
  sink tersisa yang mengandalkan kedisiplinan pemanggil; sink lain (nama file,
  note, label, dataset_name) sudah di-`escapeHtml` oleh audit 27 Sep — **terverifikasi**.
- `web_app/saved_models/*.joblib` + `models/webapp_models/*.joblib` (8 file,
  ~11 MB) ter-track publik: pickle pihak ketiga = permukaan supply-chain bila
  repo terkompromi; binari `tools/scripts/ngrok.exe` 32 MB berada lokal (untracked).
- Folder kakak `DATA/` (~179 MB, berisi email pribadi HTML mentah) berada di
  luar repo — aman dari git, tetapi rawan tertukar dengan `data/` versi repo;
  dua `emails.csv` berbeda isi (8,9 MB teks vs 31 MB word-matrix 5.172×3.002).

## 7. Yang sudah benar — jangan disentuh

1. TF-IDF di-fit **hanya** pada sisi train (tidak ada kebocoran kosakata test);
   `SelectKBest(chi2)` di-fit hanya pada train-split (`NB_XGB_PURE.py:218-221`).
2. Threshold & early stopping dari validation, **bukan** test — desainnya benar
   (objeknya yang keliru: distribusi val, H-1).
3. Overlap mentah train∩testpool = **0** (persis maupun pasca-preprocessing);
   duplikat lintas-dataset tidak ada konflik label (0 teks berlabel ganda).
4. Stratifikasi kelas pada semua split; seed 42 konsisten.
5. CSV hasil dapat direproduksi aritmetikanya dari confusion matrix-nya (§2);
   artifact threshold cocok dengan publikasi.
6. CSV/PDF/DOCX pribadi **tidak ter-track** dan tidak pernah muncul di histori
   git lokal (`git log --all --name-only` bersih untuk *.csv/*.pdf/*.docx);
   `.gitignore` menegakkan itu. (Remote tidak di-fetch — lihat coverage gap.)
7. Mode teks memakai fitur ekstra dari teks mentah (URL/email dihitung sebelum
   cleansing membuangnya) — keputusan yang benar (`NB_XGB_PURE.py:133-135`).
8. Dugaan awal auditor bahwa per-class micro di `evaluator.py:85-91` salah —
   **gugur**: diprobe dengan CM M2, hasilnya identik dengan
   `precision_recall_fscore_support` yang benar (91,23/95,14/93,15 dst.). Skor
   web untuk per-class valid, hanya metodenya tidak jelas.
9. Isolasi CUDA via subprocess + file progress/result (`run_eval_worker.py`)
   adalah pola yang masuk akal untuk Flask threading.

---

## 8. Verdict migrasi Rust / TypeScript — terukur, bukan selera

Ukuran masalah nyata: 6.028 dokumen latih, 28.051 fitur sparse, XGBoost
best-iteration 1.708 pohon kedalaman 6 (CSV rasio). Hambatan kualitas proyek ini
**bukan** bahasa/engine; ia adalah protokol evaluasi (§3–4).

| Opsi | Paritas numerik vs beku | Manfaat nyata | Biaya | Putusan |
|---|---|---|---|---|
| Rust — training penuh | Rendah: tidak ada ComplementNB/chi2-SelectKBest/`char_wb` setara di ekosistem Rust matang; reimplementasi tie-breaking `max_features` sklearn = proyek riset tersendiri | Binary tunggal | XL, risiko invalidasi tertinggi | **TOLAK** |
| TypeScript — training | Tidak ada trainer XGBoost kredibel; regex Unicode token sklearn tidak ter-porting persis | — | XL | **TOLAK** |
| Rust/TS — inferensi saja (ekspor weights/ONNX) | Tinggi **jika** dibuktikan golden-test: NB adalah model linear (ekspor bobot), XGB via ONNX (hummingbird/onnxmltools) | Portabilitas deployment (edge/browser), startup cepat | M | Opsional, hanya bila ada kebutuhan deployment nyata |
| Python — refactor paket + `sklearn.Pipeline` + config + lockfile | Tinggi: parameter beku dikunci, Pipeline menghapus slicing rapuh `[:, :n_word]` | Reproduktibilitas, test parity terhadap CSV beku | S–M | **KERJAKAN** (fondasi v2) |
| Python — protokol v2 (§9) | Angka baru, dilaporkan sebagai v2 di samping v1 | Klaim yang bisa dipertahankan | M (waktu riset, bukan kode) | **KERJAKAN** (nilai tertinggi) |

Alasan penolakan migrasi training, ringkasnya: tidak ada masalah performa yang
dibeli migrasi pada skala ini, dan setiap selisih tokenisasi/float murah hati
mengubah kosakata, skor chi2, dan pohon — angka 93%/48,2% kehilangan makna
pembandingnya, persis hal yang ingin dijaga user.

## 9. Rencana improve maksimal yang tetap valid (v2, tanpa menimpa v1)

Urut prioritas (dampak × usaha), semua sebagai file/eksperimen **baru**:

1. **Koreksi evaluasi (dampak tertinggi).** Dedup per hash teks ternormalisasi
   **sebelum** split apa pun; `GroupShuffleSplit`/GroupKFold dengan grup =
   hash teks (dan bila tersedia, pengirim/subject). Kedua metode dievaluasi
   pada **test final yang sama**, adaptasi diambil dari kolam target terpisah.
   Sertakan 814 baris tak terpakai sebagai test spam eksternal. Hasil: estimasi
   jujur pengganti 93% (angka v1 tetap tercatat sebagai v1).
2. **Ablasi satu-faktor.** Dari konfigurasi M1 persis, ubah satu variabel per
   run: (a) +adaptasi 30% bobot 8× saja; (b) lalu hyperparameter M2; (c) lalu
   fitur char/keyword; (d) lalu rentang threshold. Baru sesudah itu atribusi
   "adaptasi menyumbang sekian poin" sah.
3. **Statistik.** 5 seed × group-KFold (mean±sd), bootstrap CI + McNemar
   berpasangan M1-vs-M2 pada test yang sama; laporkan κ/MCC/PR-AUC dan
   presisi-spam pada prevalensi dinyatakan eksplisit. Uji rasio adaptasi ulang
   dengan test tetap.
4. **Threshold & kalibrasi.** Tuning pada validasi **domain target**
   (group-disjoint dari adaptasi), objective dinyatakan dari biaya
   (mis. F0,5 bila FP mahal — justifikasi tertulis), plot kurva PR +
   kalibrasi (ECE) sebelum confidence ditampilkan ke user.
5. **Bukti drift.** PSI/KL atas distribusi token & panjang, overlap kosakata
   sumber→target; ganti klaim "concept drift" menjadi apa yang terukur.
6. **Data card + cleaning script.** Versi-kan konversi 10.705 HTML mentah →
   3.314 berlabel (script + protokol label + penilai kedua bila masih bisa),
   pulihkan kolom Subject sebagai fitur pada v2, buang fitur HTML dari daftar
   atau latih pada data ber-HTML; dokumentasikan asal daftar keyword.
7. **Rekayasa.** Paket `spamml/` dengan satu sumber kebenaran konfigurasi
   (dataclass beku untuk v1), `Pipeline` end-to-end (hapus slicing manual),
   lockfile (`uv.lock`/`pip-tools`), hapus deps tak terpakai, test unit +
   parity test terhadap CSV beku (toleransi dinyatakan), simpan split-index +
   proba test setiap run untuk audit masa depan. Web: auth token / bind
   localhost default (ngrok hanya flag eksplisit), kunci single-flight GPU,
   validasi rentang `adapt_frac`/weight, kuras `stderr` worker.
8. **Baseline pembanding.** LogisticRegression TF-IDF (sering sekuat XGB pada
   teks) dan ComplementNB alpha-sweep berbasis CV target — murah, dan
   memperkuat bab perbandingan justru dengan mengancam kesimpulan sendiri.

Estimasi kasar: (1)+(2)+(3) adalah pekerjaan riset 1–2 minggu termasuk rerun
GPU; (6) tergantung ketersediaan penilai kedua; (7) 2–4 hari. Migrasi Rust/TS
tidak ada dalam daftar ini sampai inferensi lintas-platform menjadi kebutuhan
produk yang nyata.

---

## 10. Bukti audit read-only (non-mutasi)

SHA-256 (16 hex pertama) file beku **setelah** audit; mtime semuanya ≤ 2026-09
(tidak ada file proyek yang berubah pada 2026-12-14 selain laporan ini):

> Catatan v2: hash `web_app/*.py` di bawah adalah **baseline sebelum perbaikan**
> dan sudah berubah karena audit v2 memperbaiki kode (lihat
> `docs/AUDIT_V2_2026-12-14.md` §8). Hash `ml_scripts/`, `data/`, `eval_results/`,
> dan `models/webapp_models/` **tetap sama persis** sampai sekarang; verifikasi
> ulang ada di `tests/test_parity_artifacts.py` dan §12 dokumen v2.

```
6844b172545faf96 ml_scripts/NB_XGB_PURE.py
807975065247d23b ml_scripts/NB_XGB_MIX_IMPROVED.py
5dae89cb29e91ad6 ml_scripts/NB_XGB_ADAPT_RATIO_EXPERIMENT.py
d2010ac2e4bc4395 web_app/app.py
9197e6f74fa6d8f4 web_app/evaluator.py
41b1e3cb73237d02 web_app/model_pipeline.py
b035892ca05d5ac1 web_app/_shared.py
7dc84259c71afd16 web_app/run_eval_worker.py
179bcd5ff9214bfb eval_results/NB_XGB_PURE.csv
c35074ab24f3e0b9 eval_results/NB_XGB_MIX_IMPROVED.csv
b6d3b80315965ea8 eval_results/NB_XGB_ADAPT_RATIO_EXPERIMENT.csv
c40462b76e853909 models/webapp_models/thresholds.joblib
a5d0d75d15d370ef data/emails.csv
2726ff555a93c850 data/data_test_berlabel_awal.csv
```

Dugaan yang difalsifikasi selama audit (tidak dilaporkan sebagai temuan):
metrik per-class micro di evaluator (benar hasilannya, §7.8); token HTML pada
dataset beku (0 — fitur mati, dilaporkan sebagai M-2); overlap mentah
train∩test (0).

Celah coverage yang dinyatakan: `DOKUMENTASI.md` + `docs/DOKUMENTASI_WEB.md`
tidak dibaca penuh; isi docx skripsi & PNG grafik tidak diverifikasi piksel;
histori remote GitHub tidak di-fetch; rerun training tidak dilakukan (uji
efek numerik dedup adalah pekerjaan v2 pada salinan sandbox, bukan audit ini).
