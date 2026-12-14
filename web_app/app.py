import re
import math
"""
Flask Web App - Spam Email Classifier
Mode 1: Prediksi teks tunggal (NB + XGB via model pipeline)
Mode 2: Evaluasi batch CSV (Metode 1 PURE vs Metode 2 Domain Adaptation)
        Evaluasi dijalankan via subprocess agar CUDA bisa diinisialisasi
        di main thread subprocess (bukan Flask thread).
"""

import os
import sys
import io
import uuid
import json
import shutil
import tempfile
import subprocess
import threading
from flask import Flask, render_template, request, jsonify
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename
from flask_compress import Compress
from waitress import serve

def is_valid_uuid(val):
    try:
        uuid.UUID(str(val))
        return True
    except ValueError:
        return False

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

app = Flask(__name__, static_folder='static')
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024   # 100 MB
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 31536000     # 1 Tahun cache static file
Compress(app)

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["500 per day", "100 per hour"],
    storage_uri="memory://"
)

@app.errorhandler(429)
def ratelimit_handler(e):
    return jsonify({
        "ok": False,
        "error": f"Terlalu banyak permintaan. Silakan tunggu beberapa saat. ({e.description})"
    }), 429

@app.errorhandler(500)
def internal_error(e):
    return jsonify({
        "ok": False,
        "error": "Terjadi kesalahan internal pada server."
    }), 500


@app.after_request
def add_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['Referrer-Policy'] = 'same-origin'
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; "
        "img-src 'self' data:; "
        "connect-src 'self'; "
        "frame-ancestors 'self'"
    )
    if request.path.startswith('/static/'):
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
    return response


@app.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(_error):
    return jsonify({
        "ok": False,
        "error": "Ukuran file melebihi batas 100 MB."
    }), 413

PYTHON_EXE = sys.executable
WORKER     = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'run_eval_worker.py')
ROOT_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKER_CWD = ROOT_DIR

# Folder permanen untuk model hasil training (bukan temp)
SAVED_MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'saved_models')
os.makedirs(SAVED_MODELS_DIR, exist_ok=True)

# Verifikasi python exe adalah venv (bukan sistem)
_venv_python = os.path.join(ROOT_DIR, '.venv', 'Scripts', 'python.exe')
if os.path.exists(_venv_python):
    PYTHON_EXE = _venv_python

# ──────────────────────────────────────────
# HISTORY STORE (riwayat eksperimen)
# ──────────────────────────────────────────
import time as _time_mod
HISTORY_FILE       = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'experiment_history.json')
LASTreSULT_FILE   = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'last_csvresult.json')
experiment_history : list = []
history_lock       = threading.Lock()

def _load_history():
    global experiment_history
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                experiment_history = json.load(f)
            print(f"  [OK] Riwayat dimuat: {len(experiment_history)} entri")
            
            # Migration/enrichment for top10_chi2 if missing
            import tempfile
            jobs_temp_dir = os.path.join(tempfile.gettempdir(), 'spam_eval_jobs')
            updated = False
            for h in experiment_history:
                job_id = h.get('job_id')
                if not job_id: continue
                for mk in ['metode1', 'metode2']:
                    if h.get(mk) and 'top10_chi2' not in h[mk]:
                        result_path = os.path.join(jobs_temp_dir, job_id, 'result.json')
                        if os.path.exists(result_path):
                            try:
                                with open(result_path, 'r', encoding='utf-8') as rf:
                                    res_data = json.load(rf)
                                    r_mk = res_data.get('result', {}).get(mk, {})
                                    if r_mk:
                                        h[mk]['top10_chi2'] = r_mk.get('top20_chi2', [])[:10]
                                        updated = True
                            except Exception:
                                pass
            if updated:
                _save_history()
        except Exception as e:
            print(f"  [ERROR] Gagal load history: {e}")
            experiment_history = []

    # RECOVERY ABANDONED JOBS (Akibat server mati mendadak/restart)
    import time
    try:
        updated = False
        known_jobs = {h.get('job_id') for h in experiment_history if h.get('job_id')}
        if os.path.exists(JOBS_TEMP_DIR):
            for job_id in os.listdir(JOBS_TEMP_DIR):
                if job_id not in known_jobs:
                    job_dir = os.path.join(JOBS_TEMP_DIR, job_id)
                    if os.path.isdir(job_dir):
                        result_path = os.path.join(job_dir, 'result.json')
                        inp_path = os.path.join(job_dir, 'input.json')
                        
                        inp_data = {}
                        if os.path.exists(inp_path):
                            try:
                                with open(inp_path, 'r', encoding='utf-8') as f:
                                    inp_data = json.load(f)
                            except Exception: pass
                            
                        # Jika input ada, berarti job sah yang terputus
                        if inp_data:
                            status = 'error'
                            res_data = {}
                            if os.path.exists(result_path):
                                try:
                                    with open(result_path, 'r', encoding='utf-8') as rf:
                                        parsed = json.load(rf)
                                    status = parsed.get('status', 'error')
                                    res_data = parsed.get('result', {}) or {}
                                except Exception: pass
                            else:
                                status = 'error'
                                
                            summary = {
                                'job_id'       : job_id,
                                'timestamp'    : time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(os.path.getmtime(inp_path))),
                                'elapsed_s'    : 0,
                                'preset'       : inp_data.get('preset', '-'),
                                'test_dataset_name' : inp_data.get('test_dataset_name', ''),
                                'train_dataset_name': inp_data.get('train_dataset_name', ''),
                                'n_nonspam'    : inp_data.get('n_nonspam', 0),
                                'n_spam'       : inp_data.get('n_spam', 0),
                                'n_train_nonspam': inp_data.get('n_train_nonspam', 0),
                                'n_train_spam' : inp_data.get('n_train_spam', 0),
                                'adapt_frac'   : inp_data.get('adapt_frac', 0.3),
                                'adapt_weight' : inp_data.get('adapt_weight', 8.0),
                                'custom_train' : inp_data.get('train_csv_path') is not None,
                                'metode1'      : None,
                                'metode2'      : None,
                                'status'       : status,
                                'note'         : 'Interupsi (Server terputus saat proses berjalan)',
                                'label_name'   : inp_data.get('label_name', ''),
                            }
                            for mk in ['metode1', 'metode2']:
                                r = res_data.get(mk)
                                if r:
                                    summary[mk] = {
                                        'nb_acc' : r.get('naive_bayes', {}).get('accuracy'),
                                        'xgb_acc': r.get('xgboost',     {}).get('accuracy'),
                                        'nb_f1'  : r.get('naive_bayes', {}).get('f1'),
                                        'xgb_f1' : r.get('xgboost',     {}).get('f1'),
                                        'nb_cm'  : r.get('naive_bayes', {}).get('cm'),
                                        'xgb_cm' : r.get('xgboost',     {}).get('cm'),
                                        'top10_chi2': r.get('top20_chi2', [])[:10],
                                    }
                            experiment_history.append(summary)
                            updated = True
        if updated:
            # Sort terbaru di paling atas, tapi append ditaruh belakang
            # Tidak perlu disort disini karena /history otomatis membaca list.
            _save_history()
    except Exception as e:
        print(f"  [ERROR] Gagal recovery history: {e}")

def _save_history():
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            json.dump(experiment_history, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"  [ERROR] Gagal simpan history: {e}")

# ──────────────────────────────────────────
# SINGLE-TEXT PIPELINE (Mode Teks) — lazy load di background
# ──────────────────────────────────────────
pipeline       = None
pipelineready = False
pipeline_error = None
pipeline_lock  = threading.Lock()

def _load_pipeline_bg():
    """Load model di background thread saat server start."""
    global pipeline, pipelineready, pipeline_error
    try:
        from model_pipeline import SpamPipeline
        pl = SpamPipeline()
        pl.load_or_train()
        with pipeline_lock:
            pipeline       = pl
            pipelineready = True
        # Bebaskan RAM sisa import/training
        import gc; gc.collect()
        print("  [OK] Model pipeline siap (background load selesai)")
    except Exception as e:
        with pipeline_lock:
            pipeline_error = str(e)
        print(f"  [ERROR] Gagal load pipeline: {e}")

# Mulai load di background segera saat server start
threading.Thread(target=_load_pipeline_bg, daemon=True).start()

def get_pipeline():
    with pipeline_lock:
        if pipelineready:
            return pipeline
        if pipeline_error:
            raise RuntimeError(f"Gagal memuat model: {pipeline_error}")
    # Belum siap — tunggu maks 60 detik
    for _ in range(120):
        _time_mod.sleep(0.5)
        with pipeline_lock:
            if pipelineready: return pipeline
            if pipeline_error: raise RuntimeError(f"Gagal memuat model: {pipeline_error}")
    raise RuntimeError("Model timeout saat loading.")


# ──────────────────────────────────────────
# JOB STORE  (subprocess-based, CUDA-safe)
# ──────────────────────────────────────────
jobs: dict      = {}        # job_id → {status, progress_linesread, job_dir, proc}
jobs_lock       = threading.Lock()
# Satu job training pada satu waktu: dua job penuh bersamaan berebut VRAM
# dan dapat memicu fallback CPU yang mengubah hasil secara senyap.
gpu_slot        = threading.Semaphore(1)
JOBS_TEMP_DIR   = os.path.join(tempfile.gettempdir(), 'spam_eval_jobs')
os.makedirs(JOBS_TEMP_DIR, exist_ok=True)

# Panggil load history setelah JOBS_TEMP_DIR didefinisikan
_load_history()

# ── CLEANUP ZOMBIE JOBS & OLD JOBS ──
try:
    import time
    job_dirs = []
    for dname in os.listdir(JOBS_TEMP_DIR):
        dpath = os.path.join(JOBS_TEMP_DIR, dname)
        if os.path.isdir(dpath):
            job_dirs.append((dpath, os.path.getmtime(dpath)))
            rpath = os.path.join(dpath, 'result.json')
            if not os.path.exists(rpath):
                # Job terputus karena server mati
                with open(rpath, 'w', encoding='utf-8') as f:
                    json.dump({
                        'status': 'error',
                        'error': 'Training terputus karena server dimatikan/direstart.',
                        'result': None
                    }, f)
    
    # Hapus job yang usianya > 2 hari, KECUALI job yang paling baru (untuk keperluan demo)
    job_dirs.sort(key=lambda x: x[1], reverse=True) # Urutkan dari yang paling baru
    now = time.time()
    for i, (dpath, mtime) in enumerate(job_dirs):
        if i > 0 and (now - mtime) > (2 * 24 * 3600): # Lewati index 0 (job terbaru)
            shutil.rmtree(dpath, ignore_errors=True)
except Exception:
    pass


def _monitor_job(job_id: str):
    """
    Thread ringan — poll setiap 0.5 detik.
    Baca progress.jsonl secara incremental.
    Setelah subprocess exit, baca result.json.
    """
    with jobs_lock:
        job_dir = jobs[job_id]['job_dir']
        proc    = jobs[job_id]['proc']

    progress_path = os.path.join(job_dir, 'progress.jsonl')
    result_path   = os.path.join(job_dir, 'result.json')
    lines_seen    = 0

    try:
        while True:
            import time as _time

            # ── Cek Heartbeat Timeout (jika browser di close) ──
            # 10 detik terlalu agresif: tab yang di-throttle browser bisa
            # mematikan training yang sah. Default 180 detik, bisa diatur.
            heartbeat_timeout = float(os.environ.get('JOB_HEARTBEAT_TIMEOUT', '180'))
            with jobs_lock:
                last_ping = jobs[job_id].get('last_ping', _time.time())
                status = jobs[job_id].get('status')
                
            if status == 'running' and _time.time() - last_ping > heartbeat_timeout:
                with jobs_lock:
                    jobs[job_id]['cancelled'] = True
                try:
                    proc.kill()
                except Exception:
                    pass
                with jobs_lock:
                    jobs[job_id]['status'] = 'cancelled'
                    jobs[job_id]['error']  = 'Dibatalkan otomatis (browser ditutup/koneksi terputus).'
                break

            # ── Baca baris progress baru ──
            try:
                if os.path.exists(progress_path):
                    with open(progress_path, 'r', encoding='utf-8') as f:
                        all_lines = f.readlines()
                    new_lines = all_lines[lines_seen:]
                    if new_lines:
                        msgs = []
                        for ln in new_lines:
                            ln = ln.strip()
                            if ln:
                                try:
                                    msgs.append(json.loads(ln)['msg'])
                                except Exception:
                                    pass
                        if msgs:
                            with jobs_lock:
                                jobs[job_id]['progress'].extend(msgs)
                        lines_seen = len(all_lines)
            except Exception:
                pass

            # ── Cek apakah subprocess sudah selesai ──
            ret = proc.poll()
            if ret is not None:
                try:
                    proc.wait(timeout=1)
                except Exception:
                    pass
                # Tunggu sebentar agar result.json sempat ditulis
                _time.sleep(0.5)

                # Baca sisa progress terakhir
                try:
                    if os.path.exists(progress_path):
                        with open(progress_path, 'r', encoding='utf-8') as f:
                            all_lines = f.readlines()
                        msgs = []
                        for ln in all_lines[lines_seen:]:
                            ln = ln.strip()
                            if ln:
                                try:
                                    msgs.append(json.loads(ln)['msg'])
                                except Exception:
                                    pass
                        if msgs:
                            with jobs_lock:
                                jobs[job_id]['progress'].extend(msgs)
                except Exception:
                    pass

                # Baca result.json
                if os.path.exists(result_path):
                    # Retry beberapa kali — file mungkin masih ditulis
                    result_data = None
                    for attempt in range(5):
                        try:
                            with open(result_path, 'r', encoding='utf-8') as f:
                                result_data = json.load(f)
                            break
                        except Exception:
                            import time as _t2; _t2.sleep(0.3)

                    if result_data:
                        with jobs_lock:
                            jobs[job_id]['status'] = result_data.get('status', 'error')
                            jobs[job_id]['result'] = result_data.get('result')
                            jobs[job_id]['error']  = result_data.get('error')

                        # Simpan hasil terakhir ke disk agar tidak hilang saat server restart
                        if result_data.get('status') == 'done' and result_data.get('result'):
                            try:
                                
                                def _sanitize(obj):
                                    if isinstance(obj, float):
                                        return None if (math.isnan(obj) or math.isinf(obj)) else obj
                                    if isinstance(obj, dict): return {k: _sanitize(v) for k,v in obj.items()}
                                    if isinstance(obj, list): return [_sanitize(i) for i in obj]
                                    return obj
                                with open(LASTreSULT_FILE, 'w', encoding='utf-8') as _f:
                                    json.dump(_sanitize(result_data.get('result')), _f,
                                              ensure_ascii=False, indent=2)
                            except Exception:
                                pass
                    else:
                        # Baca raw dan coba strip NaN
                        try:
                            
                            raw = open(result_path, 'r', encoding='utf-8').read()
                            raw = re.sub(r':\s*NaN', ': null', raw)
                            raw = re.sub(r':\s*Infinity', ': null', raw)
                            result_data = json.loads(raw)
                            with jobs_lock:
                                jobs[job_id]['status'] = result_data.get('status', 'error')
                                jobs[job_id]['result'] = result_data.get('result')
                                jobs[job_id]['error']  = result_data.get('error')
                        except Exception as e:
                            with jobs_lock:
                                jobs[job_id]['status'] = 'error'
                                jobs[job_id]['error']  = f'Gagal parse result: {e}'
                else:
                    # result.json belum ada — stderr sudah diarahkan ke DEVNULL
                    stderr_out = ''

                    # Cek apakah memang sengaja di-cancel
                    with jobs_lock:
                        was_cancelled = jobs[job_id].get('cancelled', False)

                    if was_cancelled:
                        with jobs_lock:
                            jobs[job_id]['status'] = 'cancelled'
                            jobs[job_id]['error']  = 'Training dibatalkan oleh pengguna.'
                    else:
                        with jobs_lock:
                            jobs[job_id]['status'] = 'error'
                            jobs[job_id]['error']  = (
                                f'Worker berhenti (exit={ret}) tanpa hasil. '
                                + (stderr_out or 'Tidak ada output error.')
                            )

                    # --- ZOMBIE AVOIDANCE FIX ---
                    # Tulis result.json paksa agar status sinkron dengan disk saat di-fallback
                    try:
                        with jobs_lock:
                            final_st = jobs[job_id].get('status', 'error')
                            final_er = jobs[job_id].get('error', 'Unknown error')
                        with open(result_path, 'w', encoding='utf-8') as f:
                            json.dump({
                                'status': final_st,
                                'error': final_er,
                                'result': None
                            }, f)
                    except Exception:
                        pass

                # Cleanup temp dir — TIDAK DIHAPUS, semua file disimpan permanen untuk audit/riwayat
                # (result.json, progress.jsonl, models_*.joblib semuanya disimpan)

                # ── Simpan ke history ──
                with jobs_lock:
                    j = jobs.get(job_id, {})
                    result_data = j.get('result', {}) or {}
                    elapsed = round(_time_mod.time() - j.get('start_time', _time_mod.time()), 1)
                    inp_path = os.path.join(job_dir, 'input.json')
                    inp_data = {}
                    try:
                        with open(inp_path, 'r') as f:
                            inp_data = json.load(f)
                    except Exception:
                        pass

                summary = {
                    'job_id'       : job_id,
                    'timestamp'    : _time_mod.strftime('%Y-%m-%d %H:%M:%S'),
                    'elapsed_s'    : elapsed,
                    'preset'       : inp_data.get('preset', '-'),
                    'test_dataset_name' : inp_data.get('test_dataset_name', ''),
                    'train_dataset_name': inp_data.get('train_dataset_name', ''),
                    'n_nonspam'    : inp_data.get('n_nonspam', 0),
                    'n_spam'       : inp_data.get('n_spam', 0),
                    'n_train_nonspam': inp_data.get('n_train_nonspam', 0),
                    'n_train_spam' : inp_data.get('n_train_spam', 0),
                    'adapt_frac'   : inp_data.get('adapt_frac', 0.3),
                    'adapt_weight' : inp_data.get('adapt_weight', 8.0),
                    'custom_train' : inp_data.get('train_csv_path') is not None,
                    'metode1'      : None,
                    'metode2'      : None,
                    'status'       : j.get('status', 'unknown'),
                    'note'         : '',
                    'label_name'   : inp_data.get('label_name', ''),
                }
                for mk in ['metode1', 'metode2']:
                    r = result_data.get(mk)
                    if r:
                        summary[mk] = {
                            'nb_acc' : r.get('naive_bayes', {}).get('accuracy'),
                            'xgb_acc': r.get('xgboost',     {}).get('accuracy'),
                            'nb_f1'  : r.get('naive_bayes', {}).get('f1'),
                            'xgb_f1' : r.get('xgboost',     {}).get('f1'),
                            'nb_cm'  : r.get('naive_bayes', {}).get('cm'),
                            'xgb_cm' : r.get('xgboost',     {}).get('cm'),
                            'top10_chi2': r.get('top20_chi2', [])[:10],
                        }
                with history_lock:
                    experiment_history.append(summary)
                    if len(experiment_history) > 50:
                        experiment_history.pop(0)
                    _save_history()

                # --- MEMORY LEAK FIX ---
                # Hapus referensi memory, data sudah persisten di disk (result.json / history)
                with jobs_lock:
                    if job_id in jobs:
                        del jobs[job_id]

                break

            _time.sleep(0.5)
    except Exception as e:
        import sys as _sys
        print(f"[_monitor_job] Exception for {job_id}: {e}", file=_sys.stderr)
    finally:
        # Guaranteed subprocess cleanup — prevent zombie processes
        if proc and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except Exception:
                pass
        # Lepas slot GPU agar evaluasi berikutnya bisa jalan
        try:
            gpu_slot.release()
        except Exception:
            pass


# ──────────────────────────────────────────
# ROUTES
# ──────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')


# ---- Mode Teks: prediksi satu email ----
@app.route('/predict', methods=['POST'])
@limiter.limit("30 per minute")
def predict():
    data = request.get_json()
    if not data or 'text' not in data:
        return jsonify({'error': 'Teks email tidak ditemukan.'}), 400
        
    email_text = data['text'].strip()
    
    # ECC Validation: Mencegah payload super besar
    if len(email_text) > 150000:
        return jsonify({'error': 'Teks melebihi batas maksimal (150.000 karakter).'}), 400
        
    if not email_text:
        return jsonify({'error': 'Teks email tidak boleh kosong.'}), 400
    try:
        pl     = get_pipeline()
        result = pl.predict(email_text)
        return jsonify(result)
    except Exception:
        app.logger.exception('prediksi gagal')
        return jsonify({'error': 'Gagal memproses prediksi. Cek log server.'}), 500


@app.route('/status')
def status():
    with pipeline_lock:
        ready = pipelineready
        err   = pipeline_error
    if not ready and not err:
        return jsonify({'status': 'loading', 'message': 'Model sedang dimuat...'})
    if err:
        return jsonify({'status': 'error', 'message': err}), 500
    try:
        pl = get_pipeline()
        return jsonify({
            'status'        : 'ready',
            'nb_threshold'  : round(float(pl.best_thresh_nb),  2),
            'xgb_threshold' : round(float(pl.best_thresh_xgb), 2),
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


# ---- Mode CSV: upload & mulai evaluasi (subprocess) ----
@app.route('/evaluate', methods=['POST'])
@limiter.limit("10 per minute")
def evaluate():
    f_test  = request.files.get('file_test') or request.files.get('file')
    f_train = request.files.get('file_train')

    if not f_test:
        return jsonify({'error': 'File CSV test tidak ditemukan.'}), 400
    if not f_test.filename.lower().endswith('.csv'):
        return jsonify({'error': 'Hanya file CSV yang didukung.'}), 400
    if f_train and not f_train.filename.lower().endswith('.csv'):
        return jsonify({'error': 'File training harus berformat CSV.'}), 400

    run_m1       = request.form.get('run_m1',       'true').lower() == 'true'
    run_m2       = request.form.get('run_m2',       'true').lower() == 'true'
    adapt_frac   = float(request.form.get('adapt_frac',   0.3))
    adapt_weight = float(request.form.get('adapt_weight', 8.0))
    n_nonspam    = int(request.form.get('n_nonspam', 0))
    n_spam_val   = int(request.form.get('n_spam',    0))
    preset       = request.form.get('preset', 'fast')
    # Balance data training (0 = pakai semua)
    n_train_nonspam = int(request.form.get('n_train_nonspam', 0))
    n_train_spam    = int(request.form.get('n_train_spam',    0))

    if not run_m1 and not run_m2:
        return jsonify({'error': 'Pilih minimal satu metode.'}), 400

    # Validasi parameter agar tidak ada nilai mustahil/DoS
    if not (0.05 <= adapt_frac <= 0.90):
        return jsonify({'error': 'adapt_frac harus di antara 0.05 dan 0.90.'}), 400
    if not (0.1 <= adapt_weight <= 100.0):
        return jsonify({'error': 'adapt_weight harus di antara 0.1 dan 100.'}), 400
    if preset not in ('fast', 'full'):
        return jsonify({'error': "preset harus 'fast' atau 'full'."}), 400
    for name, val in (('n_nonspam', n_nonspam), ('n_spam', n_spam_val),
                      ('n_train_nonspam', n_train_nonspam),
                      ('n_train_spam', n_train_spam)):
        if val < 0 or val > 1_000_000:
            return jsonify({'error': f'{name} tidak valid.'}), 400

    # Buat direktori temporer untuk job ini
    job_id  = str(uuid.uuid4())
    job_dir = os.path.join(JOBS_TEMP_DIR, job_id)
    os.makedirs(job_dir, exist_ok=True)

    # Simpan file CSV ke disk (worker membacanya langsung)
    test_path  = os.path.join(job_dir, 'test.csv')
    train_path = None

    def save_csv(file_obj, path):
        # Save directly to disk (memory efficient)
        file_obj.save(path)
        # Fast line count validation without loading pandas
        count = 0
        try:
            with open(path, 'rb') as f:
                for _ in f: count += 1
        except Exception:
            pass
        return count

    n_test = save_csv(f_test, test_path)
    if n_test < 10:
        shutil.rmtree(job_dir, ignore_errors=True)
        return jsonify({'error': 'File CSV test tidak valid atau terlalu sedikit baris.'}), 400

    if f_train and f_train.filename:
        train_path = os.path.join(job_dir, 'train.csv')
        n_train = save_csv(f_train, train_path)
        if n_train < 10:
            shutil.rmtree(job_dir, ignore_errors=True)
            return jsonify({'error': 'File CSV training tidak valid.'}), 400

    train_dataset_name = secure_filename(f_train.filename) if f_train and f_train.filename else "emails.csv (bawaan)"
    test_dataset_name  = secure_filename(f_test.filename) if f_test and f_test.filename else ""

    # Tulis input.json untuk worker
    inp = {
        'test_csv_path'  : test_path,
        'train_csv_path' : train_path,
        'test_dataset_name' : test_dataset_name,
        'train_dataset_name': train_dataset_name,
        'run_m1'         : run_m1,
        'run_m2'         : run_m2,
        'adapt_frac'     : adapt_frac,
        'adapt_weight'   : adapt_weight,
        'n_nonspam'      : n_nonspam,
        'n_spam'         : n_spam_val,
        'preset'         : preset,
        'n_train_nonspam': n_train_nonspam,
        'n_train_spam'   : n_train_spam,
        'label_name'     : request.form.get('label_name', '').strip()[:100],
    }
    with open(os.path.join(job_dir, 'input.json'), 'w') as f:
        json.dump(inp, f)

    # Jalankan worker sebagai subprocess (berjalan di main thread-nya sendiri).
    # Semaphore GPU diambil di sini dan dilepas oleh _monitor_job saat selesai.
    if not gpu_slot.acquire(blocking=False):
        shutil.rmtree(job_dir, ignore_errors=True)
        return jsonify({'error': 'Masih ada evaluasi yang berjalan. '
                                 'Tunggu hingga selesai atau batalkan dulu.'}), 429
    try:
        proc = subprocess.Popen(
            [PYTHON_EXE, WORKER, job_dir],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,  # jangan PIPE: tidak ada yang menguras -> deadlock
            cwd=WORKER_CWD,
            close_fds=True, # Mencegah worker inherit socket dari Waitress
        )
    except Exception:
        gpu_slot.release()
        shutil.rmtree(job_dir, ignore_errors=True)
        app.logger.exception('gagal menjalankan worker')
        return jsonify({'error': 'Gagal menjalankan proses evaluasi.'}), 500

    with jobs_lock:
        jobs[job_id] = {
            'status'    : 'running',
            'progress'  : [],
            'result'    : None,
            'error'     : None,
            'job_dir'   : job_dir,
            'proc'      : proc,
            'start_time': _time_mod.time(),
            'last_ping' : _time_mod.time(),
        }

    # Thread ringan — hanya baca file progress & hasil
    threading.Thread(target=_monitor_job, args=(job_id,), daemon=True).start()

    return jsonify({'job_id': job_id}), 202


# ---- Prediksi realtime dari model job ----
@app.route('/predict_job', methods=['POST'])
def predict_job():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request tidak valid.'}), 400

    job_id     = data.get('job_id', '').strip()
    email_text = data.get('text', '').strip()
    metode     = data.get('metode', 'metode2')   # 'metode1' | 'metode2'

    if not job_id:
        return jsonify({'error': 'job_id tidak ditemukan.'}), 400
    if not is_valid_uuid(job_id):
        return jsonify({'error': 'job_id tidak valid.'}), 400
    if not email_text:
        return jsonify({'error': 'Teks email tidak boleh kosong.'}), 400

    with jobs_lock:
        st = jobs.get(job_id, {}).get('status')
        if st == 'running':
            return jsonify({'error': 'Model masih dilatih di latar belakang. Harap tunggu hingga proses selesai.'}), 409

    job_dir    = os.path.join(JOBS_TEMP_DIR, job_id)
    model_path = os.path.join(job_dir, f'models_{metode}.joblib')

    # Fallback ke saved_models jika job_dir sudah dihapus
    if not os.path.exists(model_path):
        model_path = os.path.join(SAVED_MODELS_DIR, f'models_{metode}.joblib')

    if not os.path.exists(model_path):
        return jsonify({'error': f'Model {metode} belum tersedia. Jalankan evaluasi terlebih dahulu.'}), 404

    try:
        from evaluator import predict_single_from_job
        import joblib
        job_models = joblib.load(model_path)
        # Pastikan XGB di CPU untuk prediksi
        try:
            job_models['xgb_model'].set_params(device='cpu')
        except Exception:
            pass
        result = predict_single_from_job(email_text, job_models)
        return jsonify(result)
    except Exception:
        app.logger.exception('prediksi dari job gagal')
        return jsonify({'error': 'Gagal memproses prediksi dari model job. Cek log server.'}), 500


# ---- Cek model apa saja yang tersedia untuk job ----
@app.route('/job_models/<job_id>')
def job_models_status(job_id):
    if not is_valid_uuid(job_id):
        return jsonify({'error': 'job_id tidak valid.'}), 400
    job_dir = os.path.join(JOBS_TEMP_DIR, job_id)
    # Cek di job_dir dulu, lalu fallback ke saved_models
    def model_exists(name):
        return (os.path.exists(os.path.join(job_dir, name)) or
                os.path.exists(os.path.join(SAVED_MODELS_DIR, name)))
    return jsonify({
        'metode1': model_exists('models_metode1.joblib'),
        'metode2': model_exists('models_metode2.joblib'),
    })


# ---- Riwayat eksperimen ----
@app.route('/history')
def get_history():
    with history_lock:
        return jsonify(list(reversed(experiment_history)))   # terbaru di atas

@app.route('/history/clear', methods=['POST'])
def clear_history():
    with history_lock:
        import shutil
        for h in experiment_history:
            jid = h.get('job_id')
            if jid:
                jd = os.path.join(JOBS_TEMP_DIR, jid)
                if os.path.exists(jd):
                    shutil.rmtree(jd, ignore_errors=True)
        experiment_history.clear()
        _save_history()
    return jsonify({'ok': True})

@app.route('/history/delete', methods=['POST'])
def delete_history_items():
    """Hapus entri riwayat berdasarkan job_id yang dipilih."""
    data = request.get_json()
    ids  = set(data.get('job_ids', []))
    if not ids:
        return jsonify({'error': 'Tidak ada job_id yang dipilih.'}), 400
        
    import shutil
    for jid in ids:
        jd = os.path.join(JOBS_TEMP_DIR, jid)
        if os.path.exists(jd):
            shutil.rmtree(jd, ignore_errors=True)
            
    with history_lock:
        before = len(experiment_history)
        experiment_history[:] = [h for h in experiment_history if h.get('job_id') not in ids]
        deleted = before - len(experiment_history)
        _save_history()
    return jsonify({'ok': True, 'deleted': deleted})

@app.route('/history/note', methods=['POST'])
def update_history_note():
    """Simpan catatan untuk satu entri riwayat."""
    data   = request.get_json()
    job_id = data.get('job_id', '')
    note   = data.get('note', '')[:300]   # max 300 karakter
    with history_lock:
        for h in experiment_history:
            if h.get('job_id') == job_id:
                h['note'] = note
                break
        _save_history()
    return jsonify({'ok': True})

@app.route('/history/pin', methods=['POST'])
def update_history_pin():
    """Toggle status pin eksperimen."""
    data = request.get_json()
    job_id = data.get('job_id', '')
    is_pinned = bool(data.get('is_pinned', False))
    with history_lock:
        for h in experiment_history:
            if h.get('job_id') == job_id:
                h['is_pinned'] = is_pinned
                break
        _save_history()
    return jsonify({'ok': True})

# ---- Hasil CSV terakhir (persist) ----
@app.route('/lastresult')
def lastresult():
    if os.path.exists(LASTreSULT_FILE):
        try:
            
            raw = open(LASTreSULT_FILE, 'r', encoding='utf-8').read()
            raw = re.sub(r':\s*NaN', ': null', raw)
            return jsonify({'result': json.loads(raw)})
        except Exception as e:
            return jsonify({'result': None, 'error': str(e)})
    return jsonify({'result': None})

@app.route('/lastresult/clear', methods=['POST'])
def clear_lastresult():
    try:
        if os.path.exists(LASTreSULT_FILE):
            os.remove(LASTreSULT_FILE)
    except Exception:
        pass
    return jsonify({'ok': True})


# ---- Preview statistik dataset sebelum training ----
@app.route('/dataset_preview', methods=['POST'])
def dataset_preview():
    f = request.files.get('file')
    if not f:
        return jsonify({'error': 'File tidak ditemukan.'}), 400
    if not f.filename.lower().endswith('.csv'):
        return jsonify({'error': 'Hanya file CSV yang didukung.'}), 400
    try:
        from evaluator import detect_columns, normalize_labels
        import pandas as pd
        content = f.read()
        df = None
        for sep in [',', ';', '\t']:
            try:
                tmp = pd.read_csv(io.BytesIO(content), sep=sep, on_bad_lines='skip')
                if len(tmp.columns) >= 2:
                    df = tmp; break
            except Exception:
                continue
        if df is None:
            return jsonify({'error': 'CSV tidak valid.'}), 400

        tc, lc = detect_columns(df)
        df2 = df.rename(columns={tc: 'Text', lc: 'Label'})
        df2['Text']  = df2['Text'].fillna('').astype(str)
        df2['Label'] = normalize_labels(df2['Label'])

        lengths = df2['Text'].str.len()
        return jsonify({
            'total'    : int(len(df2)),
            'n_nonspam': int((df2['Label'] == 0).sum()),
            'n_spam'   : int((df2['Label'] == 1).sum()),
            'text_col' : tc,
            'label_col': lc,
            'avg_len'  : round(float(lengths.mean()), 0),
            'max_len'  : int(lengths.max()),
            'min_len'  : int(lengths.min()),
            'columns'  : list(df.columns[:6]),
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 400


@app.route('/active_job')
def active_job():
    """Kembalikan job_id yang sedang running (untuk auto-resume saat refresh)."""
    with jobs_lock:
        for job_id, job in jobs.items():
            if job.get('status') == 'running':
                return jsonify({'job_id': job_id})
    return jsonify({'job_id': None})


@app.route('/job/<job_id>/cancel', methods=['POST'])
def cancel_job(job_id):
    if not is_valid_uuid(job_id):
        return jsonify({'error': 'job_id tidak valid.'}), 400
    with jobs_lock:
        job = jobs.get(job_id)
        if job:
            jobs[job_id]['cancelled'] = True   # tandai dulu sebelum kill
    if not job:
        return jsonify({'error': 'Job tidak ditemukan.'}), 404
    try:
        proc = job.get('proc')
        if proc and proc.poll() is None:
            proc.kill()
        with jobs_lock:
            jobs[job_id]['status'] = 'cancelled'
            jobs[job_id]['error']  = 'Training dibatalkan oleh pengguna.'
        return jsonify({'ok': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/job/<job_id>')
def job_status(job_id):
    if not is_valid_uuid(job_id):
        return jsonify({'error': 'job_id tidak valid.'}), 400
    with jobs_lock:
        job = jobs.get(job_id)
        if job:
            job['last_ping'] = _time_mod.time()

    if job is None:
        # Fallback: cari di disk (terjadi jika server restart saat job berjalan)
        job_dir     = os.path.join(JOBS_TEMP_DIR, job_id)
        result_path = os.path.join(job_dir, 'result.json')
        prog_path   = os.path.join(job_dir, 'progress.jsonl')

        if not os.path.exists(job_dir):
            return jsonify({'error': 'Job tidak ditemukan.'}), 404

        progress = []
        if os.path.exists(prog_path):
            
            for ln in open(prog_path, 'r', encoding='utf-8'):
                ln = ln.strip()
                if ln:
                    try:
                        progress.append(json.loads(ln)['msg'])
                    except Exception:
                        pass

        if os.path.exists(result_path):
            try:
                raw = open(result_path, 'r', encoding='utf-8').read()
                raw = re.sub(r':\s*NaN', ': null', raw)
                raw = re.sub(r':\s*Infinity', ': null', raw)
                result_data = json.loads(raw)
                return jsonify({
                    'status'  : result_data.get('status', 'done'),
                    'progress': progress,
                    'result'  : result_data.get('result'),
                    'error'   : result_data.get('error'),
                })
            except Exception as e:
                return jsonify({'status':'error','progress':progress,'result':None,'error':str(e)})

        # result.json belum ada — job masih running (tapi server restart, tidak bisa monitor)
        return jsonify({'status': 'running', 'progress': progress, 'result': None, 'error': None})

    return jsonify({
        'status'  : job['status'],
        'progress': job['progress'],
        'result'  : job['result'],
        'error'   : job['error'],
    })


if __name__ == '__main__':
    # Bind default hanya ke loopback. Membuka ke jaringan/Internet harus
    # eksplisit lewat env, karena app ini tidak punya autentikasi.
    HOST = os.environ.get('SPAM_APP_HOST', '127.0.0.1')
    PORT = int(os.environ.get('SPAM_APP_PORT', '5000'))
    ENABLE_NGROK = os.environ.get('SPAM_ENABLE_NGROK', '0') == '1'

    # Deteksi IP jaringan lokal untuk akses dari perangkat lain
    import socket
    _local_ip = '127.0.0.1'
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        _local_ip = s.getsockname()[0]
        s.close()
    except Exception:
        pass

    # ── Ngrok Tunnel (opsional, otomatis jika ngrok terinstal) ──
    _ngrok_proc = None
    def _start_ngrok():
        global _ngrok_proc
        try:
            _ngrok_proc = subprocess.Popen(
                ['ngrok', 'http', '5000', '--log', 'stdout', '--log-format', 'json'],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0,
            )
            # Tunggu ngrok siap, lalu ambil URL publik via API lokal
            import time as _t; _t.sleep(3)
            import urllib.request
            try:
                resp = urllib.request.urlopen('http://127.0.0.1:4040/api/tunnels', timeout=5)
                tunnels = json.loads(resp.read().decode())
                for t in tunnels.get('tunnels', []):
                    if t.get('proto') == 'https':
                        print(f"  Publik   : {t['public_url']}")
                        print( "  (Bisa dibuka dari mana saja, tanpa perlu 1 WiFi)\n")
                        return
                # Fallback: ambil tunnel pertama
                if tunnels.get('tunnels'):
                    print(f"  Publik   : {tunnels['tunnels'][0]['public_url']}")
                    print( "  (Bisa dibuka dari mana saja, tanpa perlu 1 WiFi)\n")
            except Exception:
                print("  Publik   : (ngrok berjalan, cek http://127.0.0.1:4040)\n")
        except FileNotFoundError:
            print("  Publik   : (ngrok tidak ditemukan, lewati)\n")
        except Exception as e:
            print(f"  Publik   : (gagal start ngrok: {e})\n")

    print("=" * 60)
    print("  Spam Email Classifier - Web App")
    print("  Mode Teks  : prediksi satu email")
    print("  Mode CSV   : evaluasi batch (subprocess, CUDA-safe)")
    print("=" * 60)
    print(f"\n  Lokal    : http://127.0.0.1:{PORT}")
    if HOST == '0.0.0.0':
        print(f"  Jaringan : http://{_local_ip}:{PORT}")
        print("  [!] Server terbuka ke jaringan TANPA autentikasi.")
    else:
        print("  Jaringan : nonaktif (set SPAM_APP_HOST=0.0.0.0 untuk membuka)")

    # Ngrok hanya jika diminta eksplisit: tunnel publik tanpa auth = risiko.
    if ENABLE_NGROK:
        _ngrok_thread = threading.Thread(target=_start_ngrok, daemon=True)
        _ngrok_thread.start()
    else:
        print("  Publik   : nonaktif (set SPAM_ENABLE_NGROK=1 untuk tunnel ngrok)")

    print( "  Model dimuat di background — halaman langsung bisa diakses")
    print( "  Menjalankan server via Waitress (Production WSGI)...\n")
    
    # Biarkan Waitress handle KeyboardInterrupt (CTRL+C) secara natural
    # agar socket tertutup dengan bersih, alih-alih di-os._exit(0) paksa.
    try:
        serve(app, host=HOST, port=PORT, threads=4,
              channel_timeout=120, recv_bytes=65536)
    finally:
        # Matikan ngrok saat server berhenti
        if _ngrok_proc and _ngrok_proc.poll() is None:
            _ngrok_proc.kill()
    
    print("\n  [INFO] Server dimatikan dengan aman.")

