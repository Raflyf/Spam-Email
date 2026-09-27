#!/usr/bin/env bash
# ============================================================
# SKRIP PEMBERSIHAN HISTORY CSV — Spam-Email
# Jalankan saat koneksi internet STABIL (bandwidth ~50+ MB)
# ============================================================

set -euo pipefail

REPO_URL="https://github.com/Raflyf/Spam-Email.git"
WORK_DIR="D:/code/skripsi_spam/_spam_email_clean"
MIRROR_DIR="${WORK_DIR}/mirror"

echo "=== PEMBERSIHAN HISTORY CSV Spam-Email ==="
echo "Folder kerja: ${WORK_DIR}"
echo ""

# 1. Bersihkan folder lama
if [ -d "${WORK_DIR}" ]; then
    echo "Membersihkan folder kerja lama..."
    rm -rf "${WORK_DIR}"
fi
mkdir -p "${WORK_DIR}"
cd "${WORK_DIR}"

# 2. Clone mirror (full history, bare repo)
echo "=== CLONE MIRROR ==="
git config --global http.postBuffer 524288000
git config --global http.lowSpeedLimit 0
git config --global http.lowSpeedTime 999999
git config --global core.compression 0

echo "Mengunduh repository (sekitar 45 MB, butuh koneksi stabil)..."
git clone --mirror "https://github.com/Raflyf/Spam-Email.git" mirror

# 3. Verifikasi CSV ada di history
echo ""
echo "=== CEK CSV DI HISTORY SEBELUM ==="
cd mirror
git log --all --oneline -- data/data_test_berlabel_awal.csv data/emails.csv | head -5

# 4. Jalankan git-filter-repo
echo ""
echo "=== MENJALANKAN git-filter-repo ==="
echo "Menghapus data_test_berlabel_awal.csv dan emails.csv dari SELURUH history..."

# Pastikan git-filter-repo tersedia
if ! command -v git-filter-repo &> /dev/null; then
    echo "Menginstall git-filter-repo..."
    pip install git-filter-repo
fi

# Jalankan filter-repo
# --invert-paths = HAPUS path yang disebut, simpan yang lain
# --force = timpa repo tanpa konfirmasi
"D:/code/skripsi_spam/Code_Spam_Email/.venv/Scripts/python.exe" -m git_filter_repo \
    --path data/data_test_berlabel_awal.csv \
    --path data/emails.csv \
    --invert-paths \
    --force

# 5. Verifikasi hasil
echo ""
echo "=== CEK HASIL ==="
echo "Commit yang menyentuh CSV setelah filter:"
git log --all --oneline -- data/data_test_berlabel_awal.csv data/emails.csv | wc -l
echo "(Harusnya 0)"

echo ""
echo "Total commit setelah filter:"
git log --all --oneline | wc -l

# 6. Push paksa ke origin
echo ""
echo "=== FORCE PUSH KE GITHUB ==="
echo "Mengirim perubahan ke remote (butuh akses write)..."
git push origin --all --force
git push origin --tags --force

# 7. Verifikasi akhir
echo ""
echo "=== VERIFIKASI AKHIR ==="
git log --all --oneline -- data/data_test_berlabel_awal.csv data/emails.csv | wc -l
echo "(Harusnya 0 - tidak ada commit lagi yang menyentuh file CSV)"

echo ""
echo "=== SELESAI ==="
echo "CSV sudah dihapus dari SELURUH history Git."
echo "Repo remote sudah bersih."
echo ""
echo "Catatan: Jalankan skrip ini HANYA saat koneksi internet stabil."
echo "Jika gagal di tengah, cukup hapus folder ${WORK_DIR} dan ulangi."