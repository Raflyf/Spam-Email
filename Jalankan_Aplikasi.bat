@echo off
cd /d "%~dp0"
echo ========================================================
echo   Memulai Aplikasi Klasifikasi Spam Email (Skripsi)
echo ========================================================
echo.

:: 1. Cek apakah Python sudah terinstall
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python tidak terdeteksi di sistem ini!
    echo Silakan install Python terlebih dahulu dari https://www.python.org/downloads/
    echo Pastikan Anda mencentang opsi "Add Python to PATH" saat proses instalasi.
    pause
    exit /b 1
)

echo [OK] Python terdeteksi.

:: 2. Deteksi Virtual Environment secara dinamis
set "VENV_ACTIVATE="

if exist "%~dp0.venv\Scripts\activate.bat" (
    set "VENV_ACTIVATE=%~dp0.venv\Scripts\activate.bat"
    echo [OK] Menggunakan Virtual Environment lokal: .venv
    goto :activate_env
)

if exist "%USERPROFILE%\.virtualenvs\global-cuda\Scripts\activate.bat" (
    set "VENV_ACTIVATE=%USERPROFILE%\.virtualenvs\global-cuda\Scripts\activate.bat"
    echo [OK] Menggunakan Global CUDA Environment: %USERPROFILE%\.virtualenvs\global-cuda
    goto :activate_env
)

if defined WORKON_HOME (
    if exist "%WORKON_HOME%\global-cuda\Scripts\activate.bat" (
        set "VENV_ACTIVATE=%WORKON_HOME%\global-cuda\Scripts\activate.bat"
        echo [OK] Menggunakan WORKON_HOME Environment: %WORKON_HOME%\global-cuda
        goto :activate_env
    )
)

:activate_env
if defined VENV_ACTIVATE (
    call "%VENV_ACTIVATE%"
) else (
    echo [INFO] Virtual environment belum tersedia, membangun .venv baru...
    python -m venv .venv
    echo [INFO] Menginstal library pendukung - butuh koneksi internet...
    call "%~dp0.venv\Scripts\activate.bat"
    pip install -r "%~dp0web_app\requirements.txt"
)

:: 3. Pindah ke folder web_app dan jalankan server
cd /d "%~dp0web_app"

echo.
echo [INFO] Menjalankan Server Localhost...
echo Silakan buka http://127.0.0.1:5000 di browser Anda.
echo Biarkan jendela hitam ini tetap terbuka selama Anda menggunakan aplikasi.
echo ========================================================
echo.

python app.py
pause
