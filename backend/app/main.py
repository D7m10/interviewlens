"""InterviewLens FastAPI app.

Run:  uvicorn app.main:app --reload   (from the backend/ folder)
"""
from __future__ import annotations

import logging
import mimetypes
import os
import re
import threading
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, Response, StreamingResponse
from pydantic import BaseModel

from . import interviews, storage
from .config import get_settings
from .llm import gemini
from .pipeline import extract, runner, segment
from .pipeline.report import render_html

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("interviewlens")

settings = get_settings()
app = FastAPI(title="InterviewLens API", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_methods=["*"], allow_headers=["*"], expose_headers=["Content-Range", "Accept-Ranges"],
)

# One heavy job at a time keeps a normal laptop responsive; others wait in "queued".
_job_lock = threading.Lock()


def _run_serialized(fn, *args) -> None:
    with _job_lock:
        fn(*args)


def _require_job(job_id: str) -> Path:
    if not storage.valid_job_id(job_id):
        raise HTTPException(404, "Job not found")
    d = storage.job_dir(job_id)
    if not d.exists():
        raise HTTPException(404, "Job not found")
    return d


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "gemini": gemini.available(), "whisper_model": settings.whisper_model}


@app.post("/api/jobs")
async def create_job(background: BackgroundTasks, file: UploadFile = File(...)) -> dict:
    """Legacy flow: upload without entered questions (questions are detected automatically)."""
    job_id = storage.new_job_id()
    storage.job_dir(job_id).mkdir(parents=True, exist_ok=True)
    await _save_upload(job_id, file, delete_on_error=True)
    background.add_task(_run_serialized, runner.run_job, job_id)
    return {"job_id": job_id}


async def _save_upload(job_id: str, file: UploadFile, delete_on_error: bool) -> None:
    ext = Path(file.filename or "").suffix.lower()
    if ext not in extract.ALLOWED_EXTENSIONS:
        if delete_on_error:
            storage.delete_job(job_id)
        raise HTTPException(400, f"Unsupported file type '{ext or '?'}'. Allowed: {', '.join(sorted(extract.ALLOWED_EXTENSIONS))}.")
    d = storage.job_dir(job_id)
    for old in d.glob("source.*"):
        old.unlink()
    dst = d / f"source{ext}"
    limit = settings.max_upload_mb * 1024 * 1024
    size = 0
    try:
        with open(dst, "wb") as out:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > limit:
                    raise HTTPException(413, f"File is larger than {settings.max_upload_mb} MB.")
                out.write(chunk)
        if size == 0:
            raise HTTPException(400, "The uploaded file is empty.")
        try:
            info = extract.probe(dst)
        except extract.MediaError as e:
            raise HTTPException(400, str(e))
    except HTTPException:
        if delete_on_error:
            storage.delete_job(job_id)
        else:
            dst.unlink(missing_ok=True)
        raise
    storage.set_status(job_id, "queued", filename=file.filename, size_bytes=size, duration_s=round(info.duration_s, 2))
    log.info("job %s: upload saved (%s, %.1f MB)", job_id, file.filename, size / 1e6)


# ---------------------------------------------------------------- company flow: interviews

@app.post("/api/interviews")
def create_interview(body: interviews.InterviewIn) -> dict:
    iv = interviews.create(body)
    return {"interview_id": iv["id"], "interview": iv}


def _require_interview(iid: str) -> dict:
    _require_job(iid)
    iv = interviews.get(iid)
    if iv is None:
        raise HTTPException(404, "Interview not found")
    return iv


@app.get("/api/interviews/{iid}")
def get_interview(iid: str) -> dict:
    iv = _require_interview(iid)
    return {**iv, "status": storage.get_status(iid), "notes": interviews.get_notes(iid)}


@app.post("/api/interviews/{iid}/recording")
async def upload_recording(iid: str, background: BackgroundTasks, file: UploadFile = File(...)) -> dict:
    iv = _require_interview(iid)
    if not iv.get("consent"):
        raise HTTPException(400, "Consent is required before uploading a recording.")
    st = storage.get_status(iid) or {}
    if st.get("stage") not in (None, "awaiting_upload", "error", "done"):
        raise HTTPException(409, "This interview is already being processed.")
    await _save_upload(iid, file, delete_on_error=False)
    background.add_task(_run_serialized, runner.run_job, iid)
    return {"job_id": iid, "interview_id": iid}


class QuestionsIn(BaseModel):
    questions: list[interviews.QuestionIn]


@app.get("/api/interviews/{iid}/questions")
def get_questions(iid: str) -> dict:
    return {"questions": _require_interview(iid)["questions"]}


@app.put("/api/interviews/{iid}/questions")
def put_questions(iid: str, body: QuestionsIn, background: BackgroundTasks) -> dict:
    _require_interview(iid)
    if not body.questions:
        raise HTTPException(400, "At least one question is required.")
    iv = interviews.set_questions(iid, body.questions)
    realigning = (storage.job_dir(iid) / "transcript.json").exists()
    if realigning:  # re-locate questions and re-analyze without re-transcribing
        storage.set_status(iid, "segmenting")
        background.add_task(_run_serialized, runner.realign, iid)
    return {"questions": iv["questions"], "realigning": realigning}


@app.get("/api/interviews/{iid}/notes")
def get_notes(iid: str) -> dict:
    _require_interview(iid)
    return interviews.get_notes(iid)


@app.put("/api/interviews/{iid}/notes")
def put_notes(iid: str, body: interviews.NotesIn) -> dict:
    _require_interview(iid)
    return interviews.set_notes(iid, body)


@app.get("/api/positions")
def list_positions() -> list[dict]:
    return interviews.positions()


@app.get("/api/question-templates")
def list_templates() -> list[dict]:
    return interviews.list_templates()


@app.post("/api/question-templates")
def create_template(body: interviews.TemplateIn) -> dict:
    return interviews.add_template(body)


@app.delete("/api/question-templates/{tid}")
def delete_template(tid: str) -> dict:
    if not interviews.delete_template(tid):
        raise HTTPException(404, "Template not found")
    return {"deleted": True}


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str) -> dict:
    _require_job(job_id)
    st = storage.get_status(job_id)
    if not st:
        raise HTTPException(404, "Job not found")
    return st


@app.get("/api/jobs/{job_id}/report")
def job_report(job_id: str) -> dict:
    d = _require_job(job_id)
    rep = storage.read_json(d / "report.json")
    if rep is None:
        raise HTTPException(409, "Report is not ready yet.")
    return rep


class SegmentsIn(BaseModel):
    segments: list[dict]


@app.put("/api/jobs/{job_id}/segments")
def update_segments(job_id: str, body: SegmentsIn, background: BackgroundTasks) -> dict:
    d = _require_job(job_id)
    if not (d / "transcript.json").exists():
        raise HTTPException(409, "The transcript is not ready yet.")
    media = storage.read_json(d / "media.json", {})
    try:
        segs = segment.sanitize_user_segments(body.segments, media.get("duration_s", 1e9))
    except (ValueError, KeyError, TypeError) as e:
        raise HTTPException(400, f"Invalid segments: {e}")
    storage.set_status(job_id, "answer_analysis")
    background.add_task(_run_serialized, runner.recompute, job_id, segs)
    return {"job_id": job_id, "segments": len(segs)}


@app.delete("/api/jobs/{job_id}")
def delete_job(job_id: str) -> dict:
    """Delete an interview / job completely: entered questions, notes, the recording, transcript, features, report."""
    _require_job(job_id)
    if not storage.delete_job(job_id) or storage.job_dir(job_id).exists():
        # e.g. Windows keeps the video locked while it is still being read by the analysis
        raise HTTPException(409, "Some files are still in use (the recording may still be processing). Try again in a moment.")
    return {"deleted": True}


@app.delete("/api/interviews/{iid}")
def delete_interview(iid: str) -> dict:
    return delete_job(iid)


_RANGE_RE = re.compile(r"bytes=(\d*)-(\d*)")


def _range_response(path: Path, request: Request) -> Response:
    """Serve a file with HTTP Range support so the browser can seek inside the video."""
    size = path.stat().st_size
    ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    if path.suffix.lower() == ".mkv":
        ctype = "video/webm"  # browsers play most mkv (vp8/vp9/opus) when labelled webm
    headers = {"Accept-Ranges": "bytes", "Content-Type": ctype}
    rng = request.headers.get("range")
    start, end = 0, size - 1
    status = 200
    if rng:
        m = _RANGE_RE.match(rng.strip())
        if not m or (not m.group(1) and not m.group(2)):
            return Response(status_code=416, headers={"Content-Range": f"bytes */{size}"})
        if m.group(1):
            start = int(m.group(1))
            end = int(m.group(2)) if m.group(2) else size - 1
        else:  # suffix range: last N bytes
            start = max(0, size - int(m.group(2)))
        end = min(end, size - 1)
        if start > end or start >= size:
            return Response(status_code=416, headers={"Content-Range": f"bytes */{size}"})
        status = 206
        headers["Content-Range"] = f"bytes {start}-{end}/{size}"
    length = end - start + 1
    headers["Content-Length"] = str(length)

    def iterfile():
        with open(path, "rb") as f:
            f.seek(start)
            remaining = length
            while remaining > 0:
                chunk = f.read(min(1024 * 512, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk

    return StreamingResponse(iterfile(), status_code=status, headers=headers, media_type=ctype)


@app.get("/api/jobs/{job_id}/media")
def job_media(job_id: str, request: Request) -> Response:
    _require_job(job_id)
    src = storage.find_source(job_id)
    if src is None:
        raise HTTPException(404, "Media not found")
    return _range_response(src, request)


@app.get("/api/jobs/{job_id}/export", response_class=HTMLResponse)
def job_export(job_id: str, lang: str = "en") -> HTMLResponse:
    rep = job_report(job_id)
    notes = interviews.get_notes(job_id) if interviews.get(job_id) else None
    return HTMLResponse(render_html(rep, lang, notes),
                        headers={"Content-Disposition": f'attachment; filename="interviewlens-report-{lang}.html"'})


# ---------------------------------------------------------------- demo

def _demo_report_path() -> Path:
    d = settings.demo_dir
    real = d / "demo_report.json"
    return real if real.exists() else d / "sample_report.json"


def _demo_media() -> Path | None:
    for p in sorted(settings.demo_dir.glob("demo_media.*")):
        return p
    return None


@app.get("/api/demo")
def demo_report() -> dict:
    path = _demo_report_path()
    rep = storage.read_json(path)
    if rep is None:
        raise HTTPException(404, "No demo report found. Run scripts/precompute_demo.py.")
    rep["job_id"] = "demo"
    rep["media_url"] = "/api/demo/media" if path.name == "demo_report.json" and _demo_media() else None
    return rep


@app.get("/api/demo/media")
def demo_media(request: Request) -> Response:
    p = _demo_media()
    if p is None:
        raise HTTPException(404, "No demo media")
    return _range_response(p, request)


@app.get("/api/demo/export", response_class=HTMLResponse)
def demo_export(lang: str = "en") -> HTMLResponse:
    return HTMLResponse(render_html(demo_report(), lang),
                        headers={"Content-Disposition": f'attachment; filename="interviewlens-demo-{lang}.html"'})


# Serve the built frontend (optional: `npm run build` → frontend/dist) from the same origin.
_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _DIST.exists() and os.environ.get("SERVE_FRONTEND", "1") == "1":
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=_DIST, html=True), name="frontend")
