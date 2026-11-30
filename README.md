# InterviewLens 🔍🎤

**Evidence-based self-review for job-interview practice** · Team **Adaptech**

[العربية](#بالعربية) · [English](#english)

> InterviewLens describes observable patterns to help you review your interview. It does not judge honesty, personality or suitability.

---

## English

### The idea
Upload a recording of a practice interview (video or audio). InterviewLens aligns **every question with its answer**, measures each answer (timing, silence, pauses, filler words, voice level/pitch variability, head/body movement), compares every answer with **your own baseline** (your median across all answers) and highlights **where your behavior changed** — with clickable timestamps that jump to the moment in the video.

| Question | Speech rate | Silence before reply | Answer pattern |
|---|---|---|---|
| Introduce yourself | normal | 1.2 s | organized |
| Talk about your project | faster than usual | 0.4 s | very detailed |
| What is your biggest weakness? | slower | 3.8 s | fragmented |

> **02:23 — What is your biggest weakness?**
> Silence before answering was longer (3.8 s vs. your typical 1.1 s). Filler words were more frequent (17.1 vs. 2.5 per 100 words). Your answer did not include a specific example of a real situation.

### Features
- Upload (drag & drop) with stage-by-stage progress; demo report opens instantly
- Interactive report: video + timeline with question blocks and observation markers, click-to-seek everywhere
- Per-question table with ↑ ↓ = indicators vs. your baseline
- Observation cards with timestamp, question and measured evidence
- Change across the interview: Spearman trend, first-third vs last-third, technical vs personal questions
- Improvement tips, each linked to evidence
- Transcript with live word highlighting (click a word to seek)
- "Edit segments" to fix question/answer boundaries → metrics recomputed without re-transcribing
- Export to HTML, delete-my-data button
- Arabic (RTL, default) / English toggle; Arabic & English speech
- Works fully offline without any API key (heuristic fallback); Gemini improves Q/A splitting and content labels

### Ethics (enforced in code, prompts and UI)
- Never judges lying, honesty, confidence, personality, emotions, stress or job suitability; no hire/no-hire, no score of the person
- No facial-expression or emotion recognition (MediaPipe blendshapes are disabled)
- Body-language metrics are observable indicators only ("head movement increased")
- Every observation carries question, timestamp and numbers vs. your own baseline
- Files are processed locally and can be deleted

### Stack (all free)
**Backend** Python · FastAPI · FFmpeg · faster-whisper · Silero VAD · librosa · OpenCV + MediaPipe Tasks · Google Gemini (free tier, optional) · sentence-transformers · pandas/numpy/scipy
**Frontend** React · Vite · TypeScript · Tailwind CSS · Recharts

See [docs/architecture.md](docs/architecture.md) for the pipeline diagram, metric definitions and design decisions.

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
The first run downloads the Whisper model (`small`, ~480 MB), the MediaPipe `.task` files and the embedding model into `backend/models/`.
Set `WHISPER_MODEL=base` in `.env` for faster processing on slow laptops.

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
Without a key the app still runs end to end using offline heuristics.

#### Tests
```bash
cd backend
pytest -q
```

#### Demo mode
- **Open demo report** works immediately with a clearly fictional synthetic sample.
- To demo a real recording without waiting: `python ../scripts/precompute_demo.py path/to/interview.mp4` (from `backend/` with the venv active). See [demo/README.md](demo/README.md).

### Project structure
```
backend/app/        FastAPI app, pipeline/, llm/gemini.py, storage.py
backend/tests/      pytest unit tests (synthetic inputs)
backend/demo_data/  sample_report.json (fictional)
frontend/src/       pages, components, i18n, api client
scripts/            precompute_demo.py, make_sample_report.py
docs/               architecture.md
```

---

## بالعربية

### الفكرة
ارفع تسجيلًا لمقابلة تدريبية (فيديو أو صوت). يطابق **InterviewLens** كل سؤال مع إجابته، ويقيس كل إجابة (التوقيت، الصمت قبل الرد، التوقفات، كلمات الحشو، تنوّع مستوى الصوت وطبقته، حركة الرأس والجسم)، ثم يقارن كل إجابة **بنمطك الشخصي** (الوسيط عبر جميع إجاباتك) ويُبرز **المواضع التي تغيّر فيها سلوكك** — مع توقيتات قابلة للنقر تنقلك مباشرة إلى اللحظة في الفيديو.

### المزايا
- رفع الملفات بالسحب والإفلات مع عرض مراحل المعالجة، وتقرير تجريبي يُفتح فورًا
- تقرير تفاعلي: فيديو + خط زمني يعرض الأسئلة وعلامات الملاحظات، والنقر في أي مكان ينقلك للحظة المطلوبة
- جدول لكل سؤال مع مؤشرات ↑ ↓ = مقارنةً بنمطك
- بطاقات ملاحظات تحتوي التوقيت والسؤال والأرقام المقاسة كدليل
- التغيّر على مدار المقابلة: البداية مقابل النهاية، والأسئلة التقنية مقابل الشخصية
- نصائح لتحسين التواصل مرتبطة بالأدلة
- نص المقابلة مع تمييز الكلمة الحالية أثناء التشغيل
- «تعديل المقاطع» لتصحيح حدود الأسئلة والإجابات وإعادة الحساب دون إعادة التفريغ
- تصدير HTML وزر «احذف بياناتي»
- واجهة عربية (من اليمين لليسار، افتراضية) وإنجليزية، ودعم الكلام العربي والإنجليزي
- يعمل دون أي مفتاح API (قواعد بديلة)، ويحسّن Gemini تقسيم الأسئلة وتحليل المحتوى

### المبادئ الأخلاقية
- لا يحكم أبدًا على الكذب أو الصدق أو الثقة أو الشخصية أو المشاعر أو التوتر أو الملاءمة للوظيفة، ولا يعطي توصية توظيف أو درجة للشخص
- لا يوجد تعرّف على تعابير الوجه أو المشاعر
- مؤشرات لغة الجسد ملاحظات قابلة للقياس فقط («زادت حركة الرأس») دون أي تفسير نفسي
- كل ملاحظة مرتبطة بسؤال وتوقيت وأرقام مقارنة بنمطك
- تتم المعالجة محليًا ويمكن حذف الملفات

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
زر «فتح تقرير تجريبي» يعمل مباشرةً بتقرير خيالي مصطنع. ولعرض تسجيل حقيقي دون انتظار شغّل:
`python ../scripts/precompute_demo.py path/to/interview.mp4`

---

MIT License · Adaptech
