# Errata Naskah Jurnal BETRIK — 2026-12-14

> **Bukan errata resmi jurnal.** Artikel yang sudah terbit **tidak diubah**.
> Dokumen ini adalah catatan pasca-terbit untuk dua tujuan: (a) transparansi
> repo kode, dan (b) bahan revisi/corrigendum berikutnya **bila penulis
> memilih**. Angka hasil terbit tetap sah dan reproducible; yang didata di sini
> hanya deskripsi parameter metode.

Dokumen ini mendata kalimat metode di `jurnal_betrik_overleaf.tex` yang **tidak
sama** dengan kode yang benar-benar dieksekusi. Semua klaim di bawah diperiksa
langsung dari file beku (`ml_scripts/NB_XGB_PURE.py`,
`ml_scripts/NB_XGB_MIX_IMPROVED.py`) memakai pencarian teks, bukan ingatan.

Yang **tidak berubah**: seluruh angka hasil (Tabel 2–6, matriks konfusi,
akurasi, grafik). Errata ini hanya menyangkut deskripsi parameter, bukan hasil.

## Ringkasan temuan

| Lokasi | Klaim naskah | Fakta di kode | Dampak |
|---|---|---|---|
| §Ekstraksi Fitur Hibrida, butir 2 (baris 233) | Character TF-IDF `max_features` = 8.000 | Metode 1 memakai **10.000**; Metode 2 memakai 8.000 | Total fitur M1 = 30.051, bukan 28.051 |
| §Ekstraksi Fitur Hibrida (baris 237) | "seluruh fitur gabungan (28.051 fitur)" | 28.051 = 20.000 + 8.000 + 51, hanya benar untuk **Metode 2** | Kalimat menjadi benar bila disebut "pada Metode 2" |
| §Pelatihan (baris 240) | XGBoost: `n_estimators`=3000, `learning_rate`=0,02, `max_depth`=6, `reg_alpha`=0,1, `reg_lambda`=2,0, early stopping 80 | Itu konfigurasi **Metode 2**. Metode 1 memakai `n_estimators`=2000, `learning_rate`=0,03, `max_depth`=7, `reg_alpha`=0,05, `reg_lambda`=1,0, `gamma`=0,3, `subsample`=0,8, `colsample_bytree`=0,7, `min_child_weight`=3, early stopping **60** | Konfigurasi M1 tidak pernah didokumentasikan |
| §Pelatihan (baris 242) | Ambang batas dicari pada rentang **0,10–0,95** | Metode 1: `np.arange(0.10, 0.95, 0.01)`. Metode 2: `np.arange(0.15, 0.85, 0.01)` | Rentang M2 lebih sempit 0,15–0,85 |
| §Pelatihan (baris 240) | CNB α = 0,05 (M1) dan α = 0,10 (M2) | Sesuai: `ComplementNB(alpha=0.05)` dan `ComplementNB(alpha=0.1)` | Tidak ada masalah |

## Bukti per temuan

### 1. Character TF-IDF M1 = 10.000

`ml_scripts/NB_XGB_PURE.py`:

```python
TfidfVectorizer(max_features=20000, ...)   # word
TfidfVectorizer(max_features=10000, ...)   # char  <- M1
```

`ml_scripts/NB_XGB_MIX_IMPROVED.py`:

```python
TfidfVectorizer(max_features=20000, ...)   # word
TfidfVectorizer(max_features=8000, ...)    # char  <- M2
```

Akibatnya total fitur M1 = 20.000 + 10.000 + 51 = **30.051**, sedangkan angka
28.051 di naskah hanya berlaku untuk M2.

### 2. Konfigurasi XGBoost berbeda per metode

| Parameter | Metode 1 (`NB_XGB_PURE.py`) | Metode 2 (`NB_XGB_MIX_IMPROVED.py`) |
|---|---|---|
| `n_estimators` | 2000 | 3000 |
| `learning_rate` | 0,03 | 0,02 |
| `max_depth` | 7 | 6 |
| `subsample` | 0,80 | 0,75 |
| `colsample_bytree` | 0,70 | 0,60 |
| `gamma` | 0,30 | 0,50 |
| `reg_alpha` | 0,05 | 0,10 |
| `reg_lambda` | 1,00 | 2,00 |
| `min_child_weight` | 3 | 5 |
| `early_stopping_rounds` | 60 | 80 |

Naskah hanya menampilkan kolom Metode 2 dan menyajikannya seolah konfigurasi
tunggal. Ini penting karena audit v2 (`docs/AUDIT_V2_2026-12-14.md`) menunjukkan
konfigurasi M2 justru **menurunkan** akurasi pada test bersih (90,98% → 87,70%),
sehingga pembaca perlu tahu bahwa M1 memakai konfigurasi berbeda.

### 3. Rentang threshold berbeda per metode

`NB_XGB_PURE.py` (Metode 1):

```python
for thr in np.arange(0.10, 0.95, 0.01):
```

`NB_XGB_MIX_IMPROVED.py` dan `NB_XGB_ADAPT_RATIO_EXPERIMENT.py` (Metode 2):

```python
for thr in np.arange(0.15, 0.85, 0.01):
```

Threshold tersimpan di `models/webapp_models/thresholds.joblib` (0,51 untuk M1
dan 0,64 untuk M2) berada di dalam kedua rentang, sehingga angka terbit tidak
berubah; yang salah hanya deskripsi rentangnya.

## Teks untuk revisi/corrigendum berikutnya (bukan untuk menyunting artikel terbit)

Gunakan blok di bawah hanya bila penulis memutuskan menerbitkan revisi atau
corrigendum. Jangan menyunting PDF/`.tex` yang sudah terbit secara diam-diam.

Ganti paragraf baris 233:

> **Character TF-IDF:** Ekstraksi n-gram karakter (rentang 3--5) untuk
> menangkap variasi ejaan kata yang sengaja disamarkan (*obfuscation*), dengan
> batas maksimal 10.000 fitur pada Metode 1 dan 8.000 fitur pada Metode 2.

Ganti kalimat baris 237:

> Untuk algoritma CNB, dilakukan seleksi fitur menggunakan uji statistik
> Chi-Square ($\chi^2$) dengan memilih 12.000 fitur terbaik agar model
> probabilistik tidak terbebani dimensionalitas tinggi. Sementara untuk
> XGBoost, seluruh fitur gabungan diproses secara langsung dengan akselerasi
> GPU berbasis CUDA: 30.051 fitur pada Metode 1 dan 28.051 fitur pada Metode 2
> (20.000 word TF-IDF + 10.000 atau 8.000 character TF-IDF + 51 fitur
> heuristik).

Ganti paragraf baris 240--242:

> Complement Naive Bayes menggunakan parameter pemulusan $\alpha = 0{,}05$ pada
> Metode 1 dan $\alpha = 0{,}10$ pada Metode 2. Untuk XGBoost, Metode 1
> menggunakan \texttt{n\_estimators} = 2000, \texttt{learning\_rate} = 0{,}03,
> \texttt{max\_depth} = 7, \texttt{subsample} = 0{,}8,
> \texttt{colsample\_bytree} = 0{,}7, \texttt{gamma} = 0{,}3,
> \texttt{reg\_alpha} = 0{,}05, \texttt{reg\_lambda} = 1{,}0,
> \texttt{min\_child\_weight} = 3, dan \textit{early stopping} 60 iterasi.
> Metode 2 menggunakan \texttt{n\_estimators} = 3000,
> \texttt{learning\_rate} = 0{,}02, \texttt{max\_depth} = 6,
> \texttt{subsample} = 0{,}75, \texttt{colsample\_bytree} = 0{,}6,
> \texttt{gamma} = 0{,}5, \texttt{reg\_alpha} = 0{,}1,
> \texttt{reg\_lambda} = 2{,}0, \texttt{min\_child\_weight} = 5, dan
> \textit{early stopping} 80 iterasi.
>
> Untuk mengoptimalkan trade-off antara Presisi dan Recall pada data yang tidak
> seimbang, ambang batas probabilitas tidak menggunakan nilai statis default
> 0,50, melainkan dioptimalkan melalui pencarian ambang batas dinamis
> (*Dynamic Threshold Tuning*) pada data validasi untuk memaksimalkan skor F1
> [23], [24]. Metode 1 mencari pada rentang 0,10--0,95, sedangkan Metode 2 pada
> rentang 0,15--0,85.

## Batas errata ini

- Tidak ada angka hasil yang diubah; seluruh matriks konfusi dan akurasi terbit
  tetap sah dan sudah direproduksi ulang oleh `tests/test_parity_artifacts.py`.
- Errata ini tidak menyentuh klaim generalisasi 93,00%. Itu dibahas terpisah
  dan berbasis eksekusi di `docs/AUDIT_V2_2026-12-14.md`.
- Naskah `.tex` **tidak** diubah otomatis oleh agen dan artikel terbit tidak
  disentuh; teks di atas hanya bahan bila penulis memilih jalur revisi resmi.
- Jalur koreksi resmi adalah corrigendum/erratum ke jurnal. Repo kode tidak
  dapat menggantikan prosedur itu, dan tidak boleh dipakai untuk menimpa
  dokumen yang sudah terbit.
