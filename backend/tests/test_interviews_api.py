from fastapi.testclient import TestClient

from app import storage
from app.main import app
from app.pipeline.report import build_report

client = TestClient(app)

BODY = {
    "job_title": "Customer Service Specialist",
    "language": "en",
    "candidate_label": "Candidate A",
    "criteria": "Clear communication",
    "consent": True,
    "questions": [
        {"text": "Can you introduce yourself?", "type": "personal", "expected_points": []},
        {"text": "Tell us about a time you dealt with an angry customer.", "type": "behavioral",
         "expected_points": ["Specific situation", "What they did", "The result", "  "]},
    ],
}


def _create(**over):
    return client.post("/api/interviews", json={**BODY, **over})


def test_create_requires_consent_and_questions():
    assert _create(consent=False).status_code == 422
    assert _create(questions=[]).status_code == 422
    assert _create(questions=[{"text": "   "}]).status_code == 422


def test_create_and_notes_decision_is_never_prefilled():
    r = _create()
    assert r.status_code == 200
    iid = r.json()["interview_id"]
    iv = client.get(f"/api/interviews/{iid}").json()
    assert iv["status"]["stage"] == "awaiting_upload"
    assert iv["questions"][1]["expected_points"] == ["Specific situation", "What they did", "The result"]
    notes = client.get(f"/api/interviews/{iid}/notes").json()
    assert notes["decision"] is None and notes["general"] == "" and notes["per_question"] == {}

    # A report being built must not touch notes or set any decision.
    rep = build_report(job_id=iid, media={"duration_s": 120, "has_video": False}, transcript={"words": []},
                       segments=[], metrics=[], content=[], source="heuristic",
                       interview=client.get(f"/api/interviews/{iid}").json())
    assert "decision" not in rep and "score" not in str(rep.keys())
    assert all(e["status"] == "not_detected" for e in rep["entered_questions"])
    assert client.get(f"/api/interviews/{iid}/notes").json()["decision"] is None

    # Only the human sets it
    qid = iv["questions"][0]["id"]
    r = client.put(f"/api/interviews/{iid}/notes", json={"general": "Good structure", "per_question": {qid: "ok"},
                                                         "decision": "hold"})
    assert r.status_code == 200 and r.json()["decision"] == "hold"
    assert client.put(f"/api/interviews/{iid}/notes", json={"decision": "hire!"}).status_code == 422
    assert client.get(f"/api/interviews/{iid}/notes").json()["per_question"] == {qid: "ok"}


def test_questions_update_and_upload_validation():
    iid = _create().json()["interview_id"]
    r = client.put(f"/api/interviews/{iid}/questions", json={"questions": [{"text": "New question?", "type": "other"}]})
    assert r.status_code == 200 and r.json()["realigning"] is False
    assert client.get(f"/api/interviews/{iid}/questions").json()["questions"][0]["text"] == "New question?"
    bad = client.post(f"/api/interviews/{iid}/recording", files={"file": ("x.txt", b"hi", "text/plain")})
    assert bad.status_code == 400
    assert storage.job_dir(iid).exists()  # interview kept after a rejected upload


def test_positions_and_templates():
    _create(job_title="Data Analyst", candidate_label="Candidate X")
    _create(job_title="data analyst", candidate_label="Candidate Y")
    pos = client.get("/api/positions").json()
    da = next(p for p in pos if p["job_title"].lower() == "data analyst")
    assert [i["candidate_label"] for i in da["interviews"]] == ["Candidate X", "Candidate Y"]
    assert all("score" not in i and "rank" not in i for i in da["interviews"])

    t = client.post("/api/question-templates", json={"name": "CS v1", "job_title": "Customer Service Specialist",
                                                     "questions": BODY["questions"]}).json()
    assert any(x["id"] == t["id"] for x in client.get("/api/question-templates").json())
    assert client.delete(f"/api/question-templates/{t['id']}").status_code == 200
    assert client.delete(f"/api/question-templates/{t['id']}").status_code == 404


def test_delete_interview_removes_everything():
    from app import storage

    iid = _create().json()["interview_id"]
    d = storage.job_dir(iid)
    (d / "source.mp4").write_bytes(b"\x00" * 2048)  # a stand-in recording
    (d / "report.json").write_text("{}", encoding="utf-8")
    assert client.delete(f"/api/interviews/{iid}").json() == {"deleted": True}
    assert not d.exists()
    assert client.get(f"/api/interviews/{iid}").status_code == 404
    assert client.delete(f"/api/interviews/{iid}").status_code == 404
    assert all(iv["id"] != iid for p in client.get("/api/positions").json() for iv in p["interviews"])


def test_delete_unknown_interview_is_404():
    assert client.delete("/api/interviews/" + "0" * 32).status_code == 404
    assert client.delete("/api/interviews/not-a-valid-id").status_code == 404