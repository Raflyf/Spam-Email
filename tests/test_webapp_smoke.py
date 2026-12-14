"""Smoke test web app tanpa dataset email (aman untuk CI publik).

Dataset pribadi tidak di-commit, jadi test ini hanya memverifikasi hal yang
tidak butuh CSV: halaman utama, header keamanan, dan endpoint yang harus
gagal-tertutup (fail closed) saat input kosong.
"""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "web_app"))


@pytest.fixture(scope="module")
def client():
    os.chdir(os.path.join(ROOT, "web_app"))
    import app as webapp
    webapp.app.config.update(TESTING=True)
    return webapp.app.test_client()


def test_index_serves_with_security_headers(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Content-Security-Policy" in r.headers
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["Referrer-Policy"] == "same-origin"


def test_predict_rejects_empty_payload(client):
    assert client.post("/predict", json={}).status_code == 400


def test_dataset_preview_rejects_empty_payload(client):
    assert client.post("/dataset_preview", json={}).status_code == 400


def test_history_endpoint_never_500(client):
    r = client.get("/history")
    assert r.status_code == 200
    assert isinstance(r.get_json(), list)


def test_job_models_rejects_unknown_id(client):
    assert client.get("/job_models/bogus").status_code == 400


def test_status_exposes_no_traceback(client):
    r = client.get("/status")
    assert r.status_code == 200
    assert b"Traceback" not in r.data
