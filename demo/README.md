# Demo interview

**Do not commit real interview videos** (`*.mp4`, `*.mov`, … are git-ignored).

## Option A — record your own (recommended, 5 minutes)

1. Two people: one reads the questions, the other answers (or record yourself reading the question aloud before answering).
2. Use a laptop webcam / phone, face and shoulders visible, quiet room.
3. Ask 5–6 questions, for example:
   - Can you introduce yourself?
   - Tell me about a project you are proud of.
   - What is your biggest weakness?
   - How do you handle work pressure?
   - Tell me about a time you dealt with failure.
   - Why do you want to join our team?
4. To make the demo interesting, answer one or two questions with a longer pause before replying and a few more "umm"s.
5. Let the interviewer end each question with clear rising intonation; the heuristic splitter (no Gemini key) relies on "?" and question words.

Arabic works too: «عرّف بنفسك»، «ما هي أكبر نقاط ضعفك؟»، «كيف تتعامل مع ضغط العمل؟».

## Option B — public mock interviews

Use only recordings you have the rights to use (e.g. your university career center's practice videos, Creative-Commons mock interviews). Do not redistribute them in this repo.

## Precompute for the live presentation

```powershell
cd backend
.\.venv\Scripts\python.exe ..\scripts\precompute_demo.py ..\demo\my_interview.mp4
```

This writes `backend/demo_data/demo_report.json` + `demo_media.mp4` (both git-ignored). The **Open demo report** button then loads instantly. Without it, the button opens the committed fictional sample report.
