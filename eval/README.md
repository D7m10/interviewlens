# InterviewLens — evaluation harness

A labeled, **clearly fictional** synthetic test set and a script that runs the full pipeline on it and compares the
output with the ground truth.

| Path | What |
|---|---|
| `cases_def.py` | the 15 interview scripts (9 Arabic, 6 English) with the intended labels |
| `make_cases.py` | builds every case with Windows TTS (two voices: interviewer / candidate) → `cases/<id>/` |
| `tts_windows.ps1` | Windows OneCore TTS helper (Arabic: Naayf / Hoda, English: David / Zira) |
| `cases/<id>/questions.json` | job + 4–6 entered questions with expected points |
| `cases/<id>/script.json` | every spoken turn with its exact start / end time |
| `cases/<id>/truth.json` | asked?, true start, answered yes/partial/no, off-topic, example, each expected point, intentional changes |
| `run_eval.py` | runs the pipeline with Gemini and with `--no-llm`, scores 9 criteria, writes `results/<timestamp>/` |
| `results/<timestamp>/summary.md` | Arabic + English result tables, every failure with its reason, most common failure pattern |
| `results/<timestamp>/details.csv` | one row per case × mode × criterion |
| `results/before_after.md` | the fixes chosen from the failures and the metrics before / after |
| `user_test/` | 10-minute moderated user test (Arabic script, results template, demo questions) |

Generated audio / video (`*.wav`, `*.mp4`) is git-ignored; regenerate it with `make_cases.py`.

## Run

```powershell
backend\.venv\Scripts\python.exe eval\make_cases.py
```

```powershell
backend\.venv\Scripts\python.exe eval\run_eval.py
```

`--no-llm` runs the offline fallback only, `--only c01,c07` runs a subset. Evaluation jobs are written to
`eval/.work/` (git-ignored), never to the app's `backend/data/`.

## The cases

| Case | Lang | What it tests |
|---|---|---|
| c01 | ar | strong, complete answers |
| c02 | ar | an off-topic answer |
| c03 | ar | general answer without an example; one expected point never mentioned |
| c04 | ar | a very short and a very long answer |
| c05 | ar | a listed question never asked + an extra unlisted question |
| c06 | ar | questions asked in a different order, in paraphrased wording |
| c07 | ar | intentional 3.5 s silence + filler words |
| c08 | ar | noisy audio (≈ 8 dB SNR) |
| c09 | ar | audio-only (WAV) |
| c10 | en | strong, complete answers |
| c11 | en | expected points covered in paraphrased words; an answer without an example |
| c12 | en | a listed question never asked + an extra unlisted question |
| c13 | en | 3.5 s silence + fillers; a clearly faster answer |
| c14 | en | very short, off-topic and very long answers |
| c15 | en | corrupted file (must give a clear error) |

Limitations: TTS voices are cleaner and more regular than real people, the video is a static image (movement
indicators are not evaluated), and the labels were written by the same team that built the pipeline.
