# RENCANA PEMBERSIHAN KEBOBORAN DATA — Spam-Email
**Dibuat:** 27 September 2026
**Status:** MENUNGGU AKSES GITHUB (butuh kredensial dari Anda)

---

## Ringkasan Masalah

Repo `Raflyf/Spam-Email` bersifat **PUBLIC** dan memuat `data/data_test_berlabel_awal.csv`
(3,7 MB, berisi **email pribadi** — nama lengkap "Rafly Firmansyah" 214×, kota domisili,
notifikasi akun). Terbuka sejak **2 Agustus 2026** (~8 minggu).

---

## LANGKAH 1 — Jadikan Repo Private (PALING CEPAT, 30 detik)

Ini menghentikan akses publik segera. Lakukan lewat browser:

1. Buka https://github.com/Raflyf/Spam-Email/settings
2. Scroll ke bawah → **Danger Zone**
3. Klik **Change repository visibility** → **Change to private**
4. Ketik nama repo untuk konfirmasi → **I understand, change repository visibility**

**Efek:** repo tidak bisa diakses publik lagi. TAPI file yang sudah terunduh/ter-cache
masih ada (GitHub Archive, Software Heritage, cache browser, fork).

---

## LANGKAH 2 — Hapus Dataset dari Riwayat Git

Setelah repo private, hapus file dari SELURUH riwayat (bukan hanya commit terbaru):

### Cara A: git filter-repo (direkomendasikan, butuh install)

```bash
# Install (sekali saja)
pip install git-filter-repo

# Clone bare
cd /tmp
git clone --mirror https://github.com/Raflyf/Spam-Email.git spam-email-clean.git
cd spam-email-clean.git

# Hapus file dari SELURUH riwayat
git filter-repo --path data/data_test_berlabel_awal.csv --path data/emails.csv --invert-paths --force

# Force push
git push --force
```

### Cara B: BFG Repo-Cleaner (alternatif, butuh Java)

```bash
# Download BFG: https://rtyley.github.io/bfg-repo-cleaner/
java -jar bfg.jar --delete-files "data_test_berlabel_awal.csv" spam-email.git
java -jar bfg.jar --delete-files "emails.csv" spam-email.git
cd spam-email.git && git reflog expire --expire=now --all && git gc --prune=now --aggressive
git push --force
```

---

## LANGKAH 3 — Perbarui .gitignore di Remote

Isi `.gitignore` baru (sudah disiapkan di `scratch/gitignore_FIXED.txt`):

```
# Datasets and Documents
# [AUDIT FIX 27 Sep] Pengecualian CSV DIHAPUS — dataset berisi data pribadi.
*.csv
*.xlsx
*.pdf
*.docx
*.tex
```

---

## LANGKAH 4 — Purge Cache GitHub (opsional tapi disarankan)

Karena file pernah publik, GitHub mungkin masih menyimpan cache di
`raw.githubusercontent.com`. Hubungi GitHub Support:

1. Buka https://support.github.com/request/remove-content
2. Isi form: "I need to purge cached content from raw.githubusercontent.com for a
   file that was accidentally exposed"
3. Sertakan URL file yang bocor

---

## LANGKAH 5 — Anonimisasi Dataset (untuk publikasi ulang)

Kalau dataset perlu dipublikasikan (mis. untuk lampiran skripsi), anonimisasi dulu:

```python
import pandas as pd, re

df = pd.read_csv('data/data_test_berlabel_awal.csv', sep=';')

# Ganti nama pribadi
df['Text'] = df['Text'].str.replace(r'\bRafly\s+Firmansyah\b', '[NAMA]', regex=True)
df['Text'] = df['Text'].str.replace(r'\bRafly\b', '[NAMA]', regex=True)

# Ganti nama institusi
for inst in ['Universitas Bina Sarana Informatika', 'UIN Syarif Hidayatullah Jakarta',
             'Universitas Gunadarma', 'Politeknik Negeri Bandung', 'Universitas Gadjah Mada',
             'Universitas Brawijaya', 'Politeknik Ketenagakerjaan']:
    df['Text'] = df['Text'].str.replace(inst, '[INSTITUSI]', regex=False)

# Ganti kota
for kota in ['Sukabumi', 'Cianjur', 'Bandung', 'Jakarta', 'Bogor', 'Depok', 'Tangerang', 'Bekasi']:
    df['Text'] = df['Text'].str.replace(r'\b' + kota + r'\b', '[KOTA]', regex=True)

# Simpan versi anonim
df.to_csv('data/data_test_berlabel_awal_ANONIM.csv', sep=';', index=False)
```

**PENTING:** anonimisasi mengubah isi teks -> **hasil model BISA BERUBAH**.
Untuk skripsi, tetap gunakan dataset ASLI secara lokal (jangan di-commit),
dan publikasikan versi anonim HANYA sebagai lampiran terpisah.

---

## Yang TIDAK Boleh Dilakukan

- ❌ Jangan commit dataset asli ke repo publik mana pun
- ❌ Jangan commit draft skripsi (.docx berisi NIM/email/telepon)
- ❌ Jangan hapus file lokal — dataset masih dipakai untuk menjalankan aplikasi

---

## Status Perbaikan Lokal (SUDAH SELESAI)

| # | Perbaikan | Status |
|---|---|---|
| 1 | XSS escape (mode_csv, mode_text, history, utils) | SELESAI |
| 2 | Bug escape rusak di highlightSpamWords | SELESAI |
| 3 | requirements.txt lengkap (flask-compress, flask-limiter, werkzeug) | SELESAI |
| 4 | .gitignore lokal: hapus pengecualian CSV, tambah *.docx/*.tex | SELESAI |
| 5 | Dokumentasi: koreksi klaim 35 keyword, Private, 100% identik | SELESAI |
| 6 | Git repo lokal (restore point) + 2 commit | SELESAI |
| 7 | Verifikasi checksum: CM tidak berubah | SELESAI |

## Status Perbaikan Remote (BELUM — butuh akses Anda)

| # | Perbaikan | Cara |
|---|---|---|
| 1 | Repo → Private | Browser: Settings → Danger Zone |
| 2 | Hapus CSV dari riwayat | `git filter-repo` (lihat Langkah 2) |
| 3 | Push .gitignore baru | `git push` setelah sambung remote |
| 4 | Purge cache GitHub | GitHub Support |
