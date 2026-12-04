# InterviewLens — Architecture

Target user: a **company evaluator** (HR / recruiter). Flow:
**Create interview (job info + ordered questions with expected points + consent) → upload recording → report → evaluator notes & human decision.**

## Data flow

```mermaid
flowchart LR
    C[Evaluator: POST /api/interviews<br/>job · questions · expected points · consent] --> J[(backend/data/jobs/&lt;id&gt;/<br/>interview.json · notes.json)]
    U[POST /api/interviews/id/recording<br/>mp4/mov/webm/mkv/mp3/wav/m4a] -->|probe + save| J
    U -->|BackgroundTask| P

    subgraph P[Pipeline · app/pipeline]
        E[extract.py<br/>FFmpeg → 16 kHz WAV] --> T[transcribe.py<br/>faster-whisper, word timestamps<br/>language from interview]
        T --> S[vad.py Silero VAD<br/>+ align.py: locate entered questions<br/>embeddings + fuzzy + order DP<br/>Gemini confirms ▸ local fallback]
        S --> A[audio_features.py<br/>librosa RMS dB + pYIN pitch<br/>frame-level cache]
        A --> V[video_features.py<br/>OpenCV + MediaPipe Pose<br/>5 fps landmark cache]
        V --> AA[answer_analysis.py<br/>metrics + answer vs question<br/>expected-points coverage<br/>Gemini ▸ embeddings + rules]
        AA --> CD[change_detection.py<br/>baseline = median<br/>robust z = x−med / 1.4826·MAD<br/>trends: Spearman, thirds, types]
        CD --> R[report.py<br/>evaluator view, AR/EN templates<br/>match status · observations · follow-ups]
    end

    R --> J
    J --> G[GET /api/jobs/id · /report · /media Range · /export]
    FE[React + Vite + Tailwind<br/>RTL/i18n] --> G
    FE -->|PUT /segments| RC[runner.recompute]
    FE -->|PUT /questions| RA[runner.realign]
    FE -->|PUT /notes| N[notes.json<br/>human-only decision]
    RC --> AA
    RA --> S
```

## Storage

One folder per interview (`backend/data/jobs/<id>/`, the interview id is also the job id so all job endpoints work):
`interview.json` (job title, language, candidate label, criteria, questions with ids/type/expected points, consent),
`notes.json` (general + per-question notes, `decision` — `null` until the evaluator sets it), `status.json`, `source.<ext>`,
`audio.wav`, `transcript.json`, `vad.json`, `audio_frames.npz`, `video_frames.npz`, `segments.json`
(`{source, segments, not_detected}`), `content.json`, `report.json`. Templates: `backend/data/templates.json`.

## Locating the entered questions (`align.py`)

1. Transcript words → sentences (split on end punctuation, ≥ 1 s gaps, or the start of a Whisper segment — Whisper
   often drops punctuation in Arabic, but its segments usually end at a change of speaker).
2. **Dialogue windows**: every run of 1–3 consecutive sentences (not crossing a ≥ 2 s silence) is a candidate. A window
   that mixes an answer tail with a question, or a question with the start of its answer, is not allowed (a question
   ends the interviewer's turn). With speaker labels (`spk` on words, e.g. from diarization) only interviewer windows
   are used; without them the confidence is multiplied by 0.9 and the UI says roles were not verified.
3. Score *W[question, window]* = max(word-level fuzzy ratio, share of the question's content words found, near-verbatim
   character ratio) blended with multilingual MiniLM cosine similarity, **+0.12** if the window has a question-like
   sentence, **−0.1** if none, **−0.03** per extra sentence.
4. Two assignments: **order-constrained** (dynamic programming, Σ(score − 0.45), 0.45 is only a floor) and
   **unconstrained** (best non-overlapping windows in any order). The unconstrained one is used only if its total gain is
   ≥ 0.15 higher; questions still missing after the ordered pass are searched in the free parts (score ≥ 0.55).
   Questions placed against the entered order are flagged `out_of_order`.
5. **Confidence** = 0.6·clip((score − 0.45)/0.4) + 0.4·clip(margin/0.2), where *margin* = score − best alternative (the
   same question elsewhere, or another entered question on the same words). `confirmed` needs confidence ≥ 0.55,
   margin ≥ 0.08, in order, not disputed; everything else is `needs_review`.
6. A short "…?" right after a matched question is added to it; unmatched question-like sentences after a pause →
   **additional questions**.
7. Answers run from the end of a question block to the start of the next block. If nothing is said in between, the answer
   is **"no answer detected"** (`answer_detected: false`): no placeholder window, no metrics, no content analysis.
8. With a Gemini key: Gemini confirms/repairs the alignment (validated or discarded). Agreement raises confidence by 0.2;
   a place only Gemini proposed is scored locally and marked; a strong local match Gemini dropped is kept as `needs_review`.
9. Every entered question gets a row in `report.match_log` (question, matched text, times, score, margin, confidence,
   source embedding / fuzzy / gemini / manual, status confirmed / needs_review / not_detected / manual).
   "Not detected" never means "not asked": the transcript or matching may have missed it.
Uncertain matches show a **Needs review** badge (and a banner with the count); **Review this match** seeks the video and
highlights the question and answer in the transcript. The evaluator can always fix it: **Edit segments** (assign a segment to an entered question, place an undetected one at the
current video time) and **Edit questions** (re-aligns from the cached transcript).

## Answer vs. question (`answer_analysis.evaluate`)

Per located answer: `answered` (yes/partial/no), `off_topic`, `has_example`, `length_label`, `organization`,
`summary` (1–2 neutral sentences), `evidence_quote`, and `points[]` — one per expected point with
`covered / partial / not_covered`, a verbatim quote and the timestamp of the supporting sentence.

* **Gemini** (JSON mode + Pydantic schema, retried once, then the fallback model) gets the job title, criteria, question,
  expected points and the numbered answer sentences; evidence sentence indices are mapped back to timestamps.
* **Offline fallback**: each expected point vs. each answer sentence by embedding cosine (≥ 0.40 covered, ≥ 0.30 partial — recalibrated on the `eval/` set;
  word overlap ≥ 0.6 / 0.3 without the model) plus intent rules — "specific situation / example" points need an example
  marker ("for example", "one time", "مثلاً", "مرة", "لما كنت"…), "result" points are covered by explicit outcome phrases
  ("as a result", "في النهاية"…), "what they did" points accept first-person action sentences. The summary falls back to
  the answer's opening sentences (labelled as such in the UI).

`match_status` per question = answered / partial / not_answered (from `answered`) or not_detected; the timeline, table and
cards are colored by it.

## Ethics in the design

* **Human decision only**: `notes.decision` is `null` by default, only `PUT /notes` can set it, nothing in the pipeline
  reads or writes it, and the report has no score/total/ranking field (unit-tested). The side-by-side view shows
  per-question evidence only.
* **Consent** is required by the API (`consent: true`) before an interview exists, and therefore before any upload.
* Gemini's system prompt contains the hard rules (no honesty/personality/emotion/stress/confidence judgement, no hire /
  no-hire, no score or ranking); all evaluator-facing sentences are deterministic templates about observable patterns.
* Candidate labels instead of names; local processing; "Delete interview" removes the video and all derived data.
* "Suggested follow-ups" (stored under `report.tips`) only suggest what to review or ask next (missing expected points,
  no example, partial answer, moments where the response pattern changed) — never a verdict.

## Stages and status

`queued → extracting_audio → transcribing → segmenting → audio_analysis → video_analysis → answer_analysis → change_detection → done` (or `error`).
Status lives in `status.json` (stage, progress %, error); the frontend polls `GET /api/jobs/{id}` every second.
Jobs run one at a time (a lock) to keep a laptop responsive.

## Per-answer metrics

| Metric | How |
|---|---|
| `silence_before_s` | end of the last question word → start of the first VAD speech segment of the reply (falls back to word timing) |
| `pause_count`, `pause_total_s`, `pauses_per_min` | gaps ≥ 0.7 s between Silero speech segments inside the answer |
| `speech_rate_wpm` | answer words ÷ (answer duration − pauses) |
| `filler_count`, `fillers_per_100_words` | configurable EN/AR filler lists + regexes for elongations (umm, uhh, اممم, آآ); "like" is skipped after "I/would/…" (verb use); "أم" (= "or") is never counted |
| `loudness_mean_db`, `loudness_var` | librosa RMS in dB over speech frames (mean, std) |
| `pitch_var` | std of pYIN f0 in semitones around the answer median |
| `head_movement` | mean frame-to-frame nose displacement (% of frame) |
| `posture_shift_events` / `_per_min` | shoulder-midpoint moves > 25 % of shoulder width vs. its median over the previous 2 s (1 s refractory) |
| `repetitive_movement_count` / `_per_min` | peaks of head+wrist speed above the person's own median + 3·MAD |
| content flags | `answered`, `off_topic`, `has_example`, `length_label`, `organization`, `question_type`, `evidence_quote` |

## Change-detection engine

* Baseline = median of each metric across all answers.
* Robust z = `(x − median) / (1.4826 · MAD)`. If MAD = 0, the scale falls back to `1.2533 · mean absolute deviation`; if that is also 0 all z = 0.
* A metric is flagged when `|z| ≥ Z_THRESHOLD` (default 1.5) **and** the absolute difference ≥ a per-metric minimum (silence 1 s, rate 15 wpm, fillers 2.5/100 words, pauses 2/min, …, see `METRIC_SPECS`). Needs ≥ 3 answers. Speech rate must also differ by ≥ 20 % of the baseline, and a pauses-per-minute flag also needs a pause-count difference of ≥ 2 (one pause in a short answer is not a pattern).
* Table arrows (↑ ↓ =) use a looser rule (|z| ≥ 1 and ≥ half the minimum difference).
* Flags of one answer are merged into one observation card. Timestamp: end of question (long silence) ▸ densest 10 s filler cluster ▸ longest pause ▸ answer start.
* Trends: Spearman ρ of each metric vs. answer order (reported when |ρ| ≥ 0.6 and first→last third change is meaningful), first third vs. last third, and question-type group means (technical vs. personal vs. behavioral). Otherwise "No clear change".
* Observation, trend and tip texts are deterministic templates in Arabic and English — no LLM writes them.

## Decisions (documented as requested)

* **Python version**: works on 3.10–3.12 (3.11 recommended). The dev machine had 3.10 / 3.13; MediaPipe and the torch stack are most reliable on ≤ 3.12.
* **FFmpeg**: system `ffmpeg` if found, otherwise the binary from the `imageio-ffmpeg` pip package, so setup works without installing FFmpeg. `ffprobe` is not required (we parse `ffmpeg -i` output).
* **Storage**: plain JSON + `.npz` files per job (no DB). Frame-level audio/video features are cached so editing segments recomputes in seconds.
* **Speaker separation**: no diarization (keeps it light). Questions are found by Gemini from the transcript, or by the heuristic; the user can fix boundaries in "Edit segments".
* **Heuristic Q/A split**: a sentence is a question if it ends in `?`/`؟` (≥ 3 words) or starts with an Arabic/English question word (≥ 4 words) after a pause ≥ 0.6 s. Short "?" right after speech inside an answer is treated as rhetorical.
* **Video sampling**: 5 fps, frames downscaled to 640 px wide; only the MediaPipe **Pose** Landmarker runs (nose, shoulders, wrists). No face model is loaded, so there is no expression, emotion or gaze analysis and video analysis is lighter.
* **Whisper**: `vad_filter=True` to suppress hallucinations on silence; `condition_on_previous_text=False` to avoid repetition loops; filler-rich `initial_prompt`.
* **Pitch**: pYIN on audio resampled to 8 kHz with 40 ms hop, in 60 s chunks (speech f0 < 400 Hz) — ~2–4× faster on CPU.
* **Routing**: hash router (`#/report/<id>`) so the built frontend can be served by FastAPI as static files without server-side SPA fallbacks.
* **Timeline direction**: always LTR (like the video's own seek bar) even in Arabic RTL mode.
* **Gemini model**: default `gemini-3.8-flash` (`gemini-2.5-flash` is no longer available to new keys) with automatic
  fallback to `gemini-3.1-flash-lite` when the main model is overloaded (503) or unavailable.
* **Legacy flow**: `POST /api/jobs` (upload without entered questions) still works and detects questions automatically.
* **Demo**: `/api/demo` serves `backend/demo_data/demo_report.json` (from `scripts/precompute_demo.py`, git-ignored because it contains a real transcript) or else the committed, clearly fictional `sample_report.json` (generated by `scripts/make_sample_report.py`). With no media, the report page uses a virtual clock so click-to-seek still works.
* **Ethics**: hard rules live in `config.HARD_RULES` (sent to Gemini as system prompt), templates avoid psychological vocabulary and a unit test checks report text for forbidden words.

## Limitations

* **No gaze / head-direction metric (removed by design).** An earlier version approximated "looking away" from the
  Face Landmarker head-pose matrix (`gaze_away_ratio`). It was removed: in a real interview the candidate naturally looks
  at the interviewer (or their screen), not at the camera, so "head turned away from the usual direction" mostly measures
  where the interviewer sits and produces misleading observations. Video indicators are now limited to head movement,
  posture shifts and repeated movement peaks from the Pose Landmarker only; the Face Landmarker model is no longer
  downloaded or run.
* **Movement indicators describe motion, not meaning.** They are compared only with the same candidate's other answers
  and never interpreted psychologically.
* **No speaker diarization.** Question/answer boundaries come from transcript alignment; the evaluator can correct them.
* **Speech recognition quality** (faster-whisper small on CPU) drops on noisy audio and strong dialects, which affects
  every downstream label.
* **Evaluation**: `eval/` holds a labeled synthetic test set (15 TTS interviews) and `run_eval.py`; results and the
  fixes chosen from them are in `eval/results/`.
