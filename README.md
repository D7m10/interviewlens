# InterviewLens 🔍🎤

**Evidence-based interview review for hiring teams** · Team **Adaptech**

[العربية](#بالعربية) · [English](#english)

> InterviewLens organizes observable evidence to support the evaluator's review. It does not judge honesty or personality and does not make hiring decisions.

---

## English

### The idea
A company records a job interview and uploads it. Before that, the recruiter enters the **questions they plan to ask**, with the **points a good answer should cover**. InterviewLens then:

1. **Locates each entered question in the recording** (multilingual embeddings + fuzzy matching, order-constrained; Gemini confirms when a key is set). Questions that were not asked are marked *not detected*; extra questions the interviewer asked are kept as *additional*.
2. **Compares each answer with its question**: answered / partially / not answered, off-topic, concrete example, length, organization, a neutral 1–2 sentence summary, and an **expected-points checklist** — each point *covered / partially / not covered* with a quote and a clickable timestamp.
3. **Detects changes in the candidate's response pattern** (silence before reply, speech rate, pauses, filler words, voice level, movement) against the **candidate's own baseline**, and attaches them to the matching question.

The evaluator reviews everything in one screen — video, timeline colored by match status, per-question cards, transcript — writes notes per question and in general, and sets the **final decision themselves**.

| Question | Answered? | Points covered | Silence before reply | Speech rate vs baseline | Answer pattern |
|---|---|---|---|---|---|
| Introduce yourself and your experience | answered | 2/2 | 1.1 s | normal | organized |
| A time you dealt with an angry customer | partially | 0/3 | 4.1 s ↑ | slower ↓ | fragmented |
| How do you prioritize waiting customers? | answered | 2/2 | 0.8 s | normal | organized |

### Flow
**Dashboard → Create interview (job info, questions + expected points, consent) → Upload recording → Report → Notes & decision**

- Reusable **question templates** per job.
- **Interviews list per job** and an optional **side-by-side view** of two interviews (per-question evidence only — no totals, scores or ranking).
- **Edit segments** (fix boundaries / place an undetected question) and **Edit questions** — both recompute without re-transcribing.
- Export the report (HTML, includes the evaluator's notes) and **delete the interview** (video + data).
- Arabic (RTL, default) / English UI; Arabic & English speech.

### Ethics (enforced in code, prompts, UI and tests)
- Never judges lying, honesty, personality, emotions, stress or confidence. No facial-expression or emotion recognition (MediaPipe blendshapes disabled).
- **Never outputs hire / no-hire, an overall candidate score or a ranking.** The final decision field is only set by the human evaluator and is never pre-filled (unit-tested).
- **Consent is required**: the evaluator must confirm the candidate was informed and agreed before a recording can be uploaded.
- Candidate labels (e.g. "Candidate A") instead of real names; files are processed locally and can be deleted.
- Every observation carries its question, a timestamp and the measured numbers vs. the candidate's own baseline.

### Stack (all free)
**Backend** Python · FastAPI · FFmpeg · faster-whisper · Silero VAD · librosa · OpenCV + MediaPipe Tasks · Google Gemini (free tier, optional) · sentence-transformers · pandas/numpy/scipy
**Frontend** React · Vite · TypeScript · Tailwind CSS · Recharts

See [docs/architecture.md](docs/architecture.md) for the pipeline, alignment algorithm, metric definitions and design decisions.

### Setup
Requirements: **Python 3.10–3.12** (3.11 recommended), **Node.js 18+**, optionally **FFmpeg** (if missing, the bundled `imageio-ffmpeg` binary is used).

#### 1. FFmpeg (optional but recommended)
- Windows: `winget install Gyan.FFmpeg`
- macOS: `brew install ffmpeg`

#### 2. Backend
Windows (PowerShell):
```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # then optionally add GEMINI_API_KEY
uvicorn app.main:app --reload
```
macOS:
```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```
The first run downloads the Whisper model (`small`), the MediaPipe `.task` files and the embedding model into `backend/models/`. Set `WHISPER_MODEL=base` in `.env` for faster processing on slow laptops.

#### 3. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173 (the dev server proxies `/api` to http://127.0.0.1:8000).

#### 4. Free Gemini API key (optional)
1. Go to https://aistudio.google.com/apikey and sign in with a Google account.
2. Click **Create API key**.
3. Put it in `backend/.env`: `GEMINI_API_KEY=...` (never commit `.env`).
`GEMINI_MODEL` (default `gemini-3.8-flash`) falls back to `GEMINI_FALLBACK_MODEL` (default `gemini-3.1-flash-lite`) when it is overloaded. Without a key the app runs fully offline with embeddings + heuristics.

#### Tests
```bash
cd backend
pytest -q
```

#### Evaluation
A labeled synthetic test set (15 clearly fictional TTS interviews, 9 Arabic / 6 English) and an evaluation script live in
[eval/](eval/README.md); the latest results and the fixes made from them are in `eval/results/`.

#### Demo mode
- **Open demo report** works immediately with a clearly fictional "Customer Service Specialist" scenario.
- To demo a real recording without waiting:
  ```bash
  python ../scripts/precompute_demo.py path/to/interview.mp4 --questions ../demo/questions_example.json
  ```
  (from `backend/` with the venv active). See [demo/README.md](demo/README.md).

### API (main endpoints)
| Method | Path | Purpose |
|---|---|---|
| POST | `/api/interviews` | job info, questions + expected points, consent → `interview_id` |
| POST | `/api/interviews/{id}/recording` | upload the recording, starts processing |
| GET/PUT | `/api/interviews/{id}/questions` | read / edit questions (re-aligns without re-transcribing) |
| GET/PUT | `/api/interviews/{id}/notes` | evaluator notes + final decision (human only) |
| GET/POST/DELETE | `/api/question-templates` | reusable question sets |
| GET | `/api/positions` | jobs → interviews (dashboard) |
| GET | `/api/jobs/{id}` · `/report` · `/media` · `/export` | status, report JSON, video with HTTP Range, HTML export |
| PUT | `/api/jobs/{id}/segments` | edit question/answer boundaries |
| DELETE | `/api/jobs/{id}` | delete interview (video + data) |
| GET | `/api/demo` | demo report |

---

## بالعربية

### الفكرة
تقوم الشركة بتسجيل مقابلة العمل ورفعها. وقبل ذلك يُدخل المقيّم **الأسئلة التي سيطرحها** مع **النقاط التي يجب أن تغطيها الإجابة الجيدة**. ثم يقوم InterviewLens بما يلي:

1. **تحديد موضع كل سؤال مُدخل في التسجيل** (تمثيلات دلالية متعددة اللغات + مطابقة نصية تقريبية مع الحفاظ على الترتيب، ويؤكدها Gemini عند توفر مفتاح). الأسئلة التي لم تُطرح تظهر كـ«لم يُكتشف»، والأسئلة الإضافية التي طرحها المحاور تُحفظ كـ«سؤال إضافي».
2. **مقارنة كل إجابة بسؤالها**: هل تمت الإجابة (نعم / جزئيًا / لا)، الخروج عن الموضوع، وجود مثال محدد، الطول، التنظيم، ملخص محايد من جملة أو جملتين، و**قائمة النقاط المتوقعة** — كل نقطة «مغطّاة / جزئيًا / غير مغطّاة» مع اقتباس وتوقيت قابل للنقر.
3. **رصد التغيّر في نمط استجابة المرشح** (الصمت قبل الرد، سرعة الكلام، التوقفات، كلمات الحشو، مستوى الصوت، الحركة) مقارنةً **بمعدل المرشح نفسه**، وربطه بالسؤال المعني.

يراجع المقيّم كل ذلك في شاشة واحدة — الفيديو، الخط الزمني الملوّن حسب حالة الإجابة، بطاقات الأسئلة، النص — ويكتب ملاحظاته لكل سؤال وملاحظات عامة، و**يحدد القرار النهائي بنفسه**.

### سير العمل
**لوحة المقابلات ← إنشاء مقابلة (بيانات الوظيفة، الأسئلة والنقاط المتوقعة، الموافقة) ← رفع التسجيل ← التقرير ← الملاحظات والقرار**

- قوالب أسئلة قابلة لإعادة الاستخدام لكل وظيفة.
- قائمة مقابلات لكل وظيفة، وعرض اختياري لمقابلتين جنبًا إلى جنب (أدلة لكل سؤال فقط — بدون مجاميع أو درجات أو ترتيب).
- «تعديل المقاطع» و«تعديل الأسئلة» مع إعادة الحساب دون إعادة التفريغ.
- تصدير التقرير (HTML مع ملاحظات المقيّم) و«حذف المقابلة» (الفيديو والبيانات).
- واجهة عربية (من اليمين لليسار، افتراضية) وإنجليزية، ودعم الكلام العربي والإنجليزي.

### المبادئ الأخلاقية
- لا يحكم أبدًا على الكذب أو الصدق أو الشخصية أو المشاعر أو التوتر أو الثقة، ولا يوجد تعرّف على تعابير الوجه أو المشاعر.
- **لا يُخرج أبدًا توصية توظيف/رفض، ولا درجة إجمالية للمرشح، ولا ترتيبًا للمرشحين.** حقل القرار النهائي يحدده المقيّم البشري فقط ولا يُعبّأ مسبقًا أبدًا (مُختبر آليًا).
- **الموافقة إلزامية**: يجب أن يؤكد المقيّم أن المرشح أُبلغ ووافق قبل رفع أي تسجيل.
- تسميات للمرشحين (مثل «المرشح أ») بدل الأسماء الحقيقية، والمعالجة محلية مع إمكانية الحذف.

### التشغيل
1. ثبّت **Python 3.11** و **Node.js 18+** (و FFmpeg اختياريًا: `winget install Gyan.FFmpeg` على ويندوز أو `brew install ffmpeg` على ماك).
2. الخادم:
   ```powershell
   cd backend
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1        # ماك: source .venv/bin/activate
   pip install -r requirements.txt
   copy .env.example .env               # ماك: cp .env.example .env
   uvicorn app.main:app --reload
   ```
3. الواجهة:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   ثم افتح http://localhost:5173
4. مفتاح Gemini المجاني (اختياري): من https://aistudio.google.com/apikey اضغط **Create API key** وضعه في `backend/.env` بالشكل `GEMINI_API_KEY=...` (لا ترفع ملف `.env` أبدًا).

### وضع العرض
زر «فتح التقرير التجريبي» يعمل مباشرةً بسيناريو خيالي لوظيفة «أخصائي خدمة عملاء». ولعرض تسجيل حقيقي دون انتظار:
`python ../scripts/precompute_demo.py path/to/interview.mp4 --questions ../demo/questions_example.json`

---

MIT License · Adaptech
