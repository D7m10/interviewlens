from fastapi.testclient import TestClient

from app import storage
from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["gemini"] is False


def test_demo_report_available():
    r = client.get("/api/demo")
    assert r.status_code == 200
    rep = r.json()
    assert rep["questions"] and rep["observations"]


def test_upload_rejects_unsupported_type():
    r = client.post("/api/jobs", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert r.status_code == 400


def test_upload_rejects_corrupted_file():
    r = client.post("/api/jobs", files={"file": ("broken.mp4", b"\x00" * 5000, "video/mp4")})
    assert r.status_code == 400


def test_media_range_and_delete():
    job_id = storage.new_job_id()
    d = storage.job_dir(job_id)
    d.mkdir(parents=True)
    (d / "source.mp4").write_bytes(bytes(range(256)) * 4)
    storage.set_status(job_id, "done")
    r = client.get(f"/api/jobs/{job_id}/media", headers={"Range": "bytes=10-19"})
    assert r.status_code == 206
    assert r.headers["content-range"] == "bytes 10-19/1024"
    assert r.content == bytes(range(10, 20))
    r = client.get(f"/api/jobs/{job_id}/media", headers={"Range": "bytes=-4"})
    assert r.status_code == 206 and r.content == bytes(range(252, 256))
    assert client.get(f"/api/jobs/{job_id}/media", headers={"Range": "bytes=5000-"}).status_code == 416
    assert client.get(f"/api/jobs/{job_id}/report").status_code == 409
    assert client.delete(f"/api/jobs/{job_id}").status_code == 200
    assert client.get(f"/api/jobs/{job_id}").status_code == 404


def test_invalid_job_id():
    assert client.get("/api/jobs/../../etc").status_code == 404
    assert client.get("/api/jobs/nothex").status_code == 404
