# Klasifikasi Spam Email (Skripsi)

Aplikasi Web berbasis **Machine Learning** untuk mengklasifikasikan email spam vs bukan spam, yang dibangun sebagai luaran dari penelitian skripsi. Aplikasi ini menggunakan **Flask (Python)** untuk *backend* dan antarmuka web modern menggunakan HTML/CSS/JS murni.

## ✦ Fitur Utama

- **Mode Teks Langsung (Real-time Testing):** Prediksi langsung apakah sebuah teks email terindikasi sebagai spam atau normal, lengkap dengan **Contoh Cepat (Quick Examples)** untuk pengujian instan.
- **Mode Evaluasi Batch (CSV):** Menguji model secara massal menggunakan dataset pengujian (`.csv`) untuk mendapatkan metrik performa (Akurasi, F1-Score, Waktu Eksekusi) dalam hitungan detik.
- **Balancing Dataset Fleksibel:** Pengaturan rasio proporsi kelas data (Spam vs Non-Spam) secara bebas dari 10:90 hingga 90:10, baik untuk *Training* maupun *Test*.
- **Perbandingan Model (Naive Bayes vs XGBoost):** Membandingkan performa dua algoritma secara *real-time* lengkap dengan grafik bar interaktif dan tabel *Confusion Matrix*.
- **Riwayat Eksperimen:** Semua hasil eksperimen tersimpan secara otomatis, dan dapat dilihat, disematkan (Pin), diberi catatan khusus, maupun dihapus sekaligus (*Batch Delete*). Terdapat **visual feedback** untuk memudahkan identifikasi data terpilih.
- **Mode Gelap (Dark Mode):** Antarmuka yang sangat responsif, mendukung HP/Mobile, dan memiliki transisi Mode Terang/Gelap yang modern.

## ◫ Cuplikan Layar (Screenshots)

<!-- Contoh: ![Demo Aplikasi Web](demo_halaman_web.png) -->

### Hasil Analisis Penelitian
Berikut adalah contoh grafik hasil komparasi algoritma yang dihasilkan dari pengujian eksperimen:

![Perbandingan Algoritma](/grafik_skripsi/Gambar_IV_Perbandingan_Metode1_vs_Metode2.png)
*(Grafik di atas membandingkan performa model menggunakan Metode 1 vs Metode 2).*

## ▶ Cara Menjalankan Aplikasi

Tidak perlu konfigurasi *server* yang rumit! Cukup ikuti langkah berikut untuk menjalankan di Windows:

1. Pastikan **Python** sudah terinstal di laptop Anda.
2. Unduh atau *Clone* repositori ini.
3. Buka folder utama repositori.
4. Klik ganda (*Double-Click*) pada file **`Jalankan_Aplikasi.bat`**.
5. Skrip akan secara otomatis membangun *Virtual Environment*, menginstal dependensi (`requirements.txt`), dan menyalakan *server*.
6. Buka peramban (Chrome/Edge) dan akses: **http://127.0.0.1:5000**

### Konfigurasi server (environment variable)

| Variabel | Default | Fungsi |
| --- | --- | --- |
| `SPAM_APP_HOST` | `127.0.0.1` | Set `0.0.0.0` untuk membuka ke jaringan lokal |
| `SPAM_APP_PORT` | `5000` | Port server |
| `SPAM_ENABLE_NGROK` | `0` | Set `1` untuk tunnel ngrok publik (tanpa autentikasi) |
| `JOB_HEARTBEAT_TIMEOUT` | `180` | Detik sebelum job dianggap terbengkalai |
| `SPAM_PERSIST_JOB_MODELS` | `1` | Set `0` saat demo/test agar model di `web_app/saved_models/` tidak tertimpa |

Aplikasi ini **tidak punya autentikasi**. Jangan buka ke Internet kecuali
untuk demo singkat dan Anda menerima risikonya.

### Menjalankan test

```cmd
.venv\Scripts\python.exe -m pytest tests -q
```

Test paritas memuat artefak model tersimpan dan memastikan confusion matrix
tetap sama dengan angka skripsi (333/17/32/318 dan 201/299/219/281).

Test end-to-end jalur evaluasi web app (dataset sintetis, tidak menimpa model):

```cmd
.venv\Scripts\python.exe experiments\e2e_webapp_job.py
```

### Eksperimen v2 (protokol bersih)

```cmd
.venv\Scripts\python.exe experiments\run_v2_ablation.py
```

Menghasilkan `eval_results/v2/ablation.json` + `ablation.csv`: tangga ablasi
F0→F3 pada test yang sama dan bebas duplikat.

*(Catatan: Aplikasi ini juga bisa diakses lewat HP asalkan HP dan Laptop terhubung di jaringan WiFi / Hotspot yang sama, dengan cara mengetikkan IP lokal laptop di browser HP).*

## ≡ Dokumentasi Ekstra

Untuk membaca ringkasan utuh penelitian, *changelog*, pemecahan masalah algoritma (mengapa Akurasi Metode 2 turun), dan alur logika aplikasi, silakan buka file **`docs/DOKUMENTASI_MODEL.md`** dan **`docs/DOKUMENTASI_WEB.md`** di repositori ini.

Hasil audit dan uji ulang (protokol dedup + group-split, ablasi GPU, validasi
eksternal, koreksi angka):

- [`docs/AUDIT_V2_2026-12-14.md`](docs/AUDIT_V2_2026-12-14.md) — hasil uji langsung + perbaikan
- [`docs/AUDIT_PENUH_2026-12-14.md`](docs/AUDIT_PENUH_2026-12-14.md) — audit baseline (read-only)
- [`docs/ERRATA_JURNAL_BETRIK.md`](docs/ERRATA_JURNAL_BETRIK.md) — catatan pasca-terbit untuk revisi berikutnya (artikel terbit tidak diubah) 

## ⚙ Teknologi

- **Kecerdasan Buatan (AI/ML):** Scikit-Learn (Naive Bayes), XGBoost
- **Backend:** Python 3, Flask, Pandas, Joblib
- **Frontend:** HTML5, CSS3, JavaScript, Chart.js
