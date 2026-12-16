"""E2E: satu evaluasi penuh lewat web app (Flask test client).

Membuktikan jalur sukses yang tidak dicakup smoke test:
  /evaluate -> worker subprocess -> progress -> result.json
  -> /job_models -> semaphore GPU dilepas -> history.

Memakai dataset sintetis kecil (bukan email pribadi) dan
SPAM_PERSIST_JOB_MODELS=0 agar model terbit di web_app/saved_models
tidak tertimpa. Semua file riwayat asli dipulihkan di blok finally.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import random
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "web_app"))
os.environ["SPAM_PERSIST_JOB_MODELS"] = "0"
os.chdir(os.path.join(ROOT, "web_app"))

import app as A  # noqa: E402


def sha256(path: str) -> str:
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def write_csv(path: str, rows, header) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def make_rows(n_per_class: int, seed: int):
    rng = random.Random(seed)
    shared = ("project budget meeting report server account team schedule "
              "review client delivery invoice payment").split()
    ham = ("agenda minutes draft attached update deadline approved "
           "document planning discussion").split()
    spam = ("winner prize free offer discount click verify urgent limited "
            "bonus claim").split()
    rows = []
    for label, pool in ((0, ham), (1, spam)):
        for i in range(n_per_class):
            words = rng.sample(shared, 5) + rng.sample(pool, 6)
            rng.shuffle(words)
            rows.append((f"ref{i} " + " ".join(words), label))
    rng.shuffle(rows)
    return rows


def main() -> int:
    hist_path = os.path.join(ROOT, "web_app", "experiment_history.json")
    last_path = os.path.join(ROOT, "web_app", "last_csvresult.json")
    backups = {p: (open(p, "rb").read() if os.path.exists(p) else None)
               for p in (hist_path, last_path)}

    saved = [os.path.join(ROOT, "web_app", "saved_models", n)
             for n in ("models_metode1.joblib", "models_metode2.joblib")]
    model_hashes = {p: sha256(p) for p in saved if os.path.exists(p)}

    tmp = tempfile.mkdtemp(prefix="spam_e2e_")
    train_csv = os.path.join(tmp, "train.csv")
    test_csv = os.path.join(tmp, "test.csv")
    write_csv(train_csv, make_rows(200, 11), ["text", "spam"])
    write_csv(test_csv, make_rows(80, 22), ["Text", "Label"])

    job_dir = None
    try:
        client = A.app.test_client()
        with open(train_csv, "rb") as ftr, open(test_csv, "rb") as fte:
            r = client.post(
                "/evaluate",
                data={
                    "file_test": (fte, "test.csv"),
                    "file_train": (ftr, "train.csv"),
                    "run_m1": "true",
                    "run_m2": "true",
                    "preset": "fast",
                    "adapt_frac": "0.3",
                    "adapt_weight": "8.0",
                },
                content_type="multipart/form-data",
            )
        assert r.status_code == 202, (r.status_code, r.data[:300])
        job_id = r.get_json()["job_id"]
        print(f"[e2e] job_id={job_id}")

        deadline = time.time() + 600
        status = None
        while time.time() < deadline:
            r = client.get(f"/job/{job_id}")
            if r.status_code == 200:
                status = r.get_json().get("status")
                if status in ("done", "error", "cancelled"):
                    break
            time.sleep(2)
        assert status == "done", f"status={status}"

        job_dir = os.path.join(A.JOBS_TEMP_DIR, job_id)
        result = json.load(open(os.path.join(job_dir, "result.json"),
                                encoding="utf-8"))
        assert result.get("status") == "done", result.get("error")

        progress = [json.loads(ln)["msg"] for ln in
                    open(os.path.join(job_dir, "progress.jsonl"),
                         encoding="utf-8") if ln.strip()]
        assert any("Model M1 ready: True" in m for m in progress)
        assert any("Model M2 ready: True" in m for m in progress)
        assert any("SPAM_PERSIST_JOB_MODELS=0" in m for m in progress)

        summary = {}
        for mk in ("metode1", "metode2"):
            block = result["result"][mk]
            n = int(block["n_test"])
            for algo in ("naive_bayes", "xgboost"):
                cm = block[algo]["cm"]
                assert sum(cm.values()) == n, (mk, algo, cm, n)
                acc = float(block[algo]["accuracy"])
                assert 0.0 <= acc <= 100.0
            summary[mk] = {
                "n_test": n,
                "nb_acc": block["naive_bayes"]["accuracy"],
                "xgb_acc": block["xgboost"]["accuracy"],
            }
        print("[e2e] result:", json.dumps(summary))

        jm = client.get(f"/job_models/{job_id}").get_json()
        assert jm == {"metode1": True, "metode2": True}, jm

        # Monitor thread menyelesaikan cleanup setelah status 'done'; beri
        # waktu singkat sampai semaphore dilepas dan history ditulis.
        for _ in range(20):
            if A.gpu_slot._value == 1:
                break
            time.sleep(0.5)
        assert A.gpu_slot._value == 1, A.gpu_slot._value

        entry = []
        for _ in range(20):
            hist = json.load(open(hist_path, encoding="utf-8"))
            entry = [h for h in hist if h.get("job_id") == job_id]
            if entry:
                break
            time.sleep(0.5)
        assert entry and entry[0]["status"] == "done", entry

        for p, h in model_hashes.items():
            assert sha256(p) == h, f"model tertimpa: {p}"

        print("[e2e] PASS: worker, progress, result, job_models, "
              "semaphore, history, model tidak tertimpa")
        return 0
    finally:
        for p, blob in backups.items():
            if blob is None:
                if os.path.exists(p):
                    os.remove(p)
            else:
                with open(p, "wb") as f:
                    f.write(blob)
        if job_dir:
            print(f"[e2e] job_dir={job_dir}")


if __name__ == "__main__":
    raise SystemExit(main())
