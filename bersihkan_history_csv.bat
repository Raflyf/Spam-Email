@echo off
REM ============================================================
REM SKRIP PEMBERSIHAN HISTORY CSV — Spam-Email (Windows)
REM Jalankan sebagai Administrator saat koneksi internet STABIL
REM ============================================================

set REPO_URL=https://github.com/Raflyf/Spam-Email.git
set WORK_DIR=%~dp0_spam_email_clean
set MIRROR_DIR=%WORK_DIR%mirror

echo ============================================================
echo PEMBERSIHAN HISTORY CSV — Spam-Email
echo Folder kerja: %WORK_DIR%
echo ============================================================
echo.

REM 1. Bersihkan folder lama
if exist "%WORK_DIR%" (
    echo Membersihkan folder kerja lama...
    rmdir /s /q "%WORK_DIR%" 2>nul
)
mkdir "%WORK_DIR%"
cd /d "%WORK_DIR%"

REM 2. Clone mirror
echo ============================================================
echo CLONE MIRROR (butuh koneksi stabil, ~45 MB)
echo ============================================================
git config --global http.postBuffer 524288000
git config --global http.lowSpeedLimit 0
git config --global http.lowSpeedTime 999999
git config --global core.compression 0

git clone --mirror "https://github.com/Raflyf/Spam-Email.git" mirror
if errorlevel 1 (
    echo GAGAL clone. Cek koneksi internet.
    pause
    exit /b 1
)

cd mirror

REM 3. Cek CSV di history
echo.
echo ============================================================
echo CEK CSV DI HISTORY SEBELUM
echo ============================================================
git log --all --oneline -- data/data_test_berlabel_awal.csv data/emails.csv | head -5

REM 4. Jalankan git-filter-repo
echo.
echo ============================================================
echo MENJALANKAN git-filter-repo
echo Menghapus data_test_berlabel_awal.csv dan emails.csv dari SELURUH history...
echo ============================================================

REM Pastikan git-filter-repo tersedia
where git-filter-repo >nul 2>nul
if errorlevel 1 (
    echo Menginstall git-filter-repo...
    pip install git-filter-repo
)

"D:/code/skripsi_spam/Code_Spam_Email/.venv/Scripts/python.exe" -m git_filter_repo ^
    --path data/data_test_berlabel_awal.csv ^
    --path data/emails.csv ^
    --invert-paths ^
    --force

if errorlevel 1 (
    echo GAGAL menjalankan git-filter-repo.
    pause
    exit /b 1
)

REM 5. Verifikasi hasil
echo.
echo ============================================================
echo CEK HASIL
echo ============================================================
echo Commit yang menyentuh CSV setelah filter:
git log --all --oneline -- data/data_test_berlabel_awal.csv data/emails.csv | find /c /v ""
echo (Harusnya 0)

echo.
echo Total commit setelah filter:
git log --all --oneline | find /c /v ""

REM 6. Push paksa
echo.
echo ============================================================
echo FORCE PUSH KE GITHUB
echo ============================================================
git push origin --all --force
if errorlevel 1 (
    echo GAGAL push. Cek kredensial / akses write.
    pause
    exit /b 1
)
git push origin --tags --force

REM 7. Verifikasi akhir
echo.
echo ============================================================
echo VERIFIKASI AKHIR
echo ============================================================
git log --all --oneline -- data/data_test_berlabel_awal.csv data/emails.csv | find /c /v ""
echo (Harusnya 0 - tidak ada commit lagi yang menyentuh file CSV)

echo.
echo ============================================================
echo SELESAI
echo ============================================================
echo CSV sudah dihapus dari SELURUH history Git.
echo Repo remote sudah bersih.
echo.
echo Catatan: Jalankan skrip ini HANYA saat koneksi internet stabil.
echo Jika gagal di tengah, hapus folder %WORK_DIR% dan ulangi.
pause