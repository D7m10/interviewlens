"""Interviews created by a company evaluator: job info, ordered questions with expected
points, consent, evaluator notes and the human-only final decision; plus reusable
question templates.

An interview shares its id and folder with its processing job
(``backend/data/jobs/<id>/``), so all existing job endpoints keep working:

    interview.json   job info, questions, consent (written by the evaluator)
    notes.json       evaluator notes + final decision (only ever written by the evaluator)

Templates live in ``backend/data/templates.json``.
"""
from __future__ import annotations

import time
import uuid
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from . import storage
from .config import get_settings

QuestionType = Literal["personal", "technical", "behavioral", "other"]
Decision = Literal["advance", "hold", "reject", "undecided"]


class QuestionIn(BaseModel):
    id: str | None = None
    text: str = Field(min_length=1, max_length=1000)
    type: QuestionType = "other"
    expected_points: list[str] = Field(default_factory=list)

    @field_validator("text")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("question text is required")
        return v

    @field_validator("expected_points")
    @classmethod
    def _points(cls, v: list[str]) -> list[str]:
        return [p.strip() for p in v if p and p.strip()][:12]


class InterviewIn(BaseModel):
    job_title: str = Field(min_length=1, max_length=200)
    language: Literal["ar", "en", "auto"] = "auto"
    candidate_label: str = Field(default="Candidate", max_length=100)
    criteria: str = Field(default="", max_length=4000)
    questions: list[QuestionIn] = Field(min_length=1, max_length=50)
    consent: bool

    @field_validator("consent")
    @classmethod
    def _consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError("the candidate must be informed and agree to the recording and its analysis")
        return v


class NotesIn(BaseModel):
    general: str = Field(default="", max_length=20000)
    per_question: dict[str, str] = Field(default_factory=dict)
    decision: Decision | None = None


class TemplateIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    job_title: str = Field(default="", max_length=200)
    questions: list[QuestionIn] = Field(min_length=1, max_length=50)


def _with_ids(questions: list[QuestionIn]) -> list[dict]:
    out, seen = [], set()
    for k, q in enumerate(questions):
        qid = q.id if q.id and q.id not in seen else f"q{k + 1}-{uuid.uuid4().hex[:6]}"
        seen.add(qid)
        out.append({"id": qid, "order": k, "text": q.text, "type": q.type, "expected_points": q.expected_points})
    return out


def create(data: InterviewIn) -> dict:
    iid = storage.new_job_id()
    d = storage.job_dir(iid)
    d.mkdir(parents=True, exist_ok=True)
    interview = {
        "id": iid,
        "job_title": data.job_title.strip(),
        "language": data.language,
        "candidate_label": (data.candidate_label or "Candidate").strip() or "Candidate",
        "criteria": data.criteria.strip(),
        "questions": _with_ids(data.questions),
        "consent": True,
        "consent_at": time.time(),
        "created_at": time.time(),
    }
    storage.write_json(d / "interview.json", interview)
    storage.write_json(d / "notes.json", empty_notes())
    storage.set_status(iid, "awaiting_upload", progress=0)
    return interview


def get(iid: str) -> dict | None:
    return storage.read_json(storage.job_dir(iid) / "interview.json")


def set_questions(iid: str, questions: list[QuestionIn]) -> dict:
    interview = get(iid)
    if interview is None:
        raise KeyError(iid)
    interview["questions"] = _with_ids(questions)
    storage.write_json(storage.job_dir(iid) / "interview.json", interview)
    return interview


def empty_notes() -> dict:
    # The decision is never pre-filled: only the human evaluator sets it.
    return {"general": "", "per_question": {}, "decision": None, "updated_at": None}


def get_notes(iid: str) -> dict:
    return storage.read_json(storage.job_dir(iid) / "notes.json") or empty_notes()


def set_notes(iid: str, notes: NotesIn) -> dict:
    data = {"general": notes.general, "per_question": {k: v for k, v in notes.per_question.items() if v.strip()},
            "decision": notes.decision, "updated_at": time.time()}
    storage.write_json(storage.job_dir(iid) / "notes.json", data)
    return data


def positions() -> list[dict]:
    """Interviews grouped by job title. No scores, totals or ranking — just a list."""
    groups: dict[str, dict] = {}
    jobs_dir = get_settings().jobs_dir
    for d in jobs_dir.iterdir() if jobs_dir.exists() else []:
        if not (d / "interview.json").exists():
            continue
        iv = storage.read_json(d / "interview.json")
        st = storage.read_json(d / "status.json", {}) or {}
        notes = storage.read_json(d / "notes.json") or empty_notes()
        key = iv["job_title"].strip().lower()
        g = groups.setdefault(key, {"job_title": iv["job_title"], "interviews": []})
        g["interviews"].append({
            "id": iv["id"], "candidate_label": iv["candidate_label"], "created_at": iv["created_at"],
            "stage": st.get("stage"), "error": st.get("error"), "decision": notes.get("decision"),
            "question_count": len(iv["questions"]),
        })
    out = list(groups.values())
    for g in out:
        g["interviews"].sort(key=lambda x: x["created_at"])  # chronological, never ranked
    out.sort(key=lambda g: g["job_title"].lower())
    return out


# ---------------------------------------------------------------- templates

def _templates_path():
    return get_settings().data_dir / "templates.json"


def list_templates() -> list[dict]:
    return storage.read_json(_templates_path(), []) or []


def add_template(t: TemplateIn) -> dict:
    items = list_templates()
    tpl = {"id": uuid.uuid4().hex, "name": t.name.strip(), "job_title": t.job_title.strip(),
           "questions": [{"text": q.text, "type": q.type, "expected_points": q.expected_points} for q in t.questions],
           "created_at": time.time()}
    items.append(tpl)
    storage.write_json(_templates_path(), items)
    return tpl


def delete_template(tid: str) -> bool:
    items = list_templates()
    keep = [t for t in items if t["id"] != tid]
    storage.write_json(_templates_path(), keep)
    return len(keep) != len(items)
