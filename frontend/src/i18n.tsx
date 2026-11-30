import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import type { Bi, Lang } from './types'

const dict = {
  appTagline: { en: 'Evidence-based interview self-review', ar: 'مراجعة ذاتية للمقابلات قائمة على الأدلة' },
  disclaimer: {
    en: 'InterviewLens describes observable patterns to help you review your interview. It does not judge honesty, personality or suitability.',
    ar: 'يصف InterviewLens أنماطًا ملحوظة لمساعدتك على مراجعة مقابلتك. ولا يحكم على الصدق أو الشخصية أو الملاءمة للوظيفة.',
  },
  team: { en: 'Built by Adaptech', ar: 'من تطوير فريق Adaptech' },
  heroTitle: { en: 'See how each answer compares with your own baseline', ar: 'اكتشف كيف تختلف كل إجابة عن نمطك المعتاد' },
  heroText: {
    en: 'Upload a recording of a practice interview. InterviewLens aligns every question with your answer, measures timing, fillers, voice and movement, and highlights where your pattern changed — with timestamps you can click.',
    ar: 'ارفع تسجيلًا لمقابلة تدريبية. يطابق InterviewLens كل سؤال مع إجابتك، ويقيس التوقيت وكلمات الحشو والصوت والحركة، ويُبرز المواضع التي تغيّر فيها نمطك — مع توقيتات يمكنك النقر عليها.',
  },
  dropHere: { en: 'Drag & drop your interview video or audio here', ar: 'اسحب ملف الفيديو أو الصوت هنا وأفلته' },
  orBrowse: { en: 'or click to choose a file', ar: 'أو انقر لاختيار ملف' },
  formats: { en: 'MP4, MOV, WEBM, MKV, MP3, WAV, M4A · up to 500 MB', ar: 'MP4، MOV، WEBM، MKV، MP3، WAV، M4A · حتى 500 ميجابايت' },
  privacy: {
    en: 'Privacy: files are processed locally on this computer and can be deleted at any time.',
    ar: 'الخصوصية: تتم معالجة الملفات محليًا على هذا الجهاز ويمكن حذفها في أي وقت.',
  },
  openDemo: { en: 'Open demo report', ar: 'فتح تقرير تجريبي' },
  uploading: { en: 'Uploading…', ar: 'جارٍ الرفع…' },
  processing: { en: 'Analyzing your interview', ar: 'جارٍ تحليل مقابلتك' },
  processingHint: { en: 'This runs on your CPU and may take a few minutes.', ar: 'تتم المعالجة على المعالج وقد تستغرق بضع دقائق.' },
  tryAgain: { en: 'Try another file', ar: 'جرّب ملفًا آخر' },
  stage_queued: { en: 'Waiting in queue', ar: 'في قائمة الانتظار' },
  stage_extracting_audio: { en: 'Extracting audio', ar: 'استخراج الصوت' },
  stage_transcribing: { en: 'Transcribing speech', ar: 'تحويل الكلام إلى نص' },
  stage_segmenting: { en: 'Finding questions & answers', ar: 'تحديد الأسئلة والإجابات' },
  stage_audio_analysis: { en: 'Analyzing voice', ar: 'تحليل الصوت' },
  stage_video_analysis: { en: 'Analyzing movement', ar: 'تحليل الحركة' },
  stage_answer_analysis: { en: 'Analyzing each answer', ar: 'تحليل كل إجابة' },
  stage_change_detection: { en: 'Detecting changes', ar: 'رصد التغيّرات' },
  stage_done: { en: 'Done', ar: 'اكتمل' },
  stage_error: { en: 'Error', ar: 'خطأ' },
  home: { en: 'New analysis', ar: 'تحليل جديد' },
  loading: { en: 'Loading report…', ar: 'جارٍ تحميل التقرير…' },
  sampleBanner: {
    en: 'Fictional sample report with synthetic data — no real person or video. Process a real recording or run the demo script to replace it.',
    ar: 'تقرير نموذجي خيالي ببيانات مصطنعة — لا يوجد شخص أو فيديو حقيقي. عالج تسجيلًا حقيقيًا أو شغّل سكربت العرض لاستبداله.',
  },
  noMedia: { en: 'No video for this sample — the timeline still plays a virtual clock.', ar: 'لا يوجد فيديو لهذا النموذج — يعمل الخط الزمني بساعة افتراضية.' },
  play: { en: 'Play', ar: 'تشغيل' },
  pause: { en: 'Pause', ar: 'إيقاف' },
  timeline: { en: 'Interview timeline', ar: 'الخط الزمني للمقابلة' },
  question: { en: 'Question', ar: 'السؤال' },
  answer: { en: 'Answer', ar: 'الإجابة' },
  observation: { en: 'Observation', ar: 'ملاحظة' },
  perQuestion: { en: 'Per-question overview', ar: 'نظرة عامة لكل سؤال' },
  perQuestionHint: { en: '↑ ↓ = compare each answer with your own median across all answers.', ar: '↑ ↓ = مقارنة كل إجابة بالوسيط الخاص بك عبر جميع الإجابات.' },
  colTime: { en: 'Time', ar: 'الوقت' },
  colRate: { en: 'Speech rate', ar: 'معدل الكلام' },
  colSilence: { en: 'Silence before reply', ar: 'الصمت قبل الرد' },
  colFillers: { en: 'Fillers /100 words', ar: 'الحشو /100 كلمة' },
  colPattern: { en: 'Answer pattern', ar: 'نمط الإجابة' },
  colType: { en: 'Type', ar: 'النوع' },
  colMovement: { en: 'Head movement · turned away', ar: 'حركة الرأس · الالتفات' },
  rate_faster: { en: 'faster than usual', ar: 'أسرع من المعتاد' },
  rate_slower: { en: 'slower', ar: 'أبطأ' },
  rate_typical: { en: 'normal', ar: 'طبيعي' },
  rate_na: { en: '–', ar: '–' },
  pattern_organized: { en: 'organized', ar: 'منظمة' },
  pattern_somewhat_organized: { en: 'somewhat organized', ar: 'منظمة نسبيًا' },
  pattern_fragmented: { en: 'fragmented', ar: 'متقطعة' },
  pattern_short: { en: 'short', ar: 'قصيرة' },
  pattern_very_detailed: { en: 'very detailed', ar: 'مفصّلة جدًا' },
  type_personal: { en: 'personal', ar: 'شخصي' },
  type_technical: { en: 'technical', ar: 'تقني' },
  type_behavioral: { en: 'behavioral', ar: 'سلوكي' },
  type_other: { en: 'other', ar: 'أخرى' },
  observations: { en: 'Observations', ar: 'الملاحظات' },
  observationsHint: { en: 'Only clear deviations from your own baseline are shown.', ar: 'تُعرض فقط الانحرافات الواضحة عن نمطك المعتاد.' },
  noObservations: { en: 'No clear deviations — your answers were consistent.', ar: 'لا توجد انحرافات واضحة — كانت إجاباتك متسقة.' },
  jump: { en: 'Jump to moment', ar: 'انتقل إلى اللحظة' },
  evidence: { en: 'Evidence', ar: 'الدليل' },
  value: { en: 'this answer', ar: 'هذه الإجابة' },
  baseline: { en: 'your baseline', ar: 'معدلك' },
  sev_high: { en: 'clear change', ar: 'تغيّر واضح' },
  sev_medium: { en: 'change', ar: 'تغيّر' },
  sev_low: { en: 'content note', ar: 'ملاحظة محتوى' },
  flag_answered_no: { en: 'did not address question', ar: 'لم تتناول السؤال' },
  flag_answered_partial: { en: 'partially answered', ar: 'إجابة جزئية' },
  flag_off_topic: { en: 'off topic', ar: 'خارج الموضوع' },
  flag_no_example: { en: 'no concrete example', ar: 'بدون مثال محدد' },
  flag_too_short: { en: 'short answer', ar: 'إجابة قصيرة' },
  flag_too_long: { en: 'long answer', ar: 'إجابة طويلة' },
  flag_fragmented: { en: 'fragmented', ar: 'متقطعة' },
  changeAcross: { en: 'Change across the interview', ar: 'التغيّر على مدار المقابلة' },
  startVsEnd: { en: 'Start vs end (first third vs last third)', ar: 'البداية مقابل النهاية (الثلث الأول مقابل الأخير)' },
  firstThird: { en: 'First third', ar: 'الثلث الأول' },
  lastThird: { en: 'Last third', ar: 'الثلث الأخير' },
  perQuestionTrend: { en: 'Per-question trend', ar: 'الاتجاه لكل سؤال' },
  tips: { en: 'Communication improvement tips', ar: 'نصائح لتحسين التواصل' },
  noTips: { en: 'No specific tips — keep practicing with full mock interviews.', ar: 'لا توجد نصائح محددة — استمر في التدرب بمقابلات محاكاة كاملة.' },
  transcript: { en: 'Transcript', ar: 'النص' },
  transcriptHint: { en: 'Click any word to jump there.', ar: 'انقر على أي كلمة للانتقال إليها.' },
  editSegments: { en: 'Edit segments', ar: 'تعديل المقاطع' },
  editHint: {
    en: 'Fix where each question and answer starts/ends (seconds). Use “now” to take the current video time. Metrics are recomputed without re-transcribing.',
    ar: 'صحّح بداية ونهاية كل سؤال وإجابة (بالثواني). استخدم «الآن» لأخذ الوقت الحالي للفيديو. يُعاد حساب المقاييس دون إعادة التفريغ.',
  },
  qStart: { en: 'Question start', ar: 'بداية السؤال' },
  qEnd: { en: 'Question end', ar: 'نهاية السؤال' },
  aStart: { en: 'Answer start', ar: 'بداية الإجابة' },
  aEnd: { en: 'Answer end', ar: 'نهاية الإجابة' },
  now: { en: 'now', ar: 'الآن' },
  addSegment: { en: 'Add question at current time', ar: 'إضافة سؤال عند الوقت الحالي' },
  remove: { en: 'Remove', ar: 'حذف' },
  save: { en: 'Save & recompute', ar: 'حفظ وإعادة الحساب' },
  cancel: { en: 'Cancel', ar: 'إلغاء' },
  recomputing: { en: 'Recomputing…', ar: 'جارٍ إعادة الحساب…' },
  demoNoEdit: { en: 'Editing is disabled for the demo report.', ar: 'التعديل غير متاح في التقرير التجريبي.' },
  questionText: { en: 'Question text', ar: 'نص السؤال' },
  deleteData: { en: 'Delete my data', ar: 'احذف بياناتي' },
  deleteConfirm: { en: 'Delete this recording and its report permanently?', ar: 'حذف هذا التسجيل وتقريره نهائيًا؟' },
  exportReport: { en: 'Export report (HTML)', ar: 'تصدير التقرير (HTML)' },
  warnings: { en: 'Notes about this analysis', ar: 'ملاحظات حول هذا التحليل' },
  source_gemini: { en: 'Content analysis: Gemini', ar: 'تحليل المحتوى: Gemini' },
  source_heuristic: { en: 'Content analysis: offline heuristics', ar: 'تحليل المحتوى: قواعد دون اتصال' },
  source_user: { en: 'Segments edited by you', ar: 'مقاطع معدّلة بواسطتك' },
  source_sample: { en: 'Synthetic sample', ar: 'نموذج مصطنع' },
  questionsCount: { en: 'questions', ar: 'أسئلة' },
  duration: { en: 'Duration', ar: 'المدة' },
  quote: { en: 'From your answer', ar: 'من إجابتك' },
  metric: { en: 'Metric', ar: 'المقياس' },
  overview: { en: 'Overview', ar: 'نظرة عامة' },
  details: { en: 'Details', ar: 'التفاصيل' },
  notFound: { en: 'Report not found.', ar: 'لم يتم العثور على التقرير.' },
} satisfies Record<string, Bi>

export type Key = keyof typeof dict

type Ctx = { lang: Lang; setLang: (l: Lang) => void; t: (k: Key) => string; bi: (b?: Bi | null) => string; dir: 'rtl' | 'ltr' }
const I18nContext = createContext<Ctx | null>(null)

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLang] = useState<Lang>(() => (localStorage.getItem('il.lang') as Lang) || 'ar')
  const dir = lang === 'ar' ? 'rtl' : 'ltr'
  useEffect(() => {
    localStorage.setItem('il.lang', lang)
    document.documentElement.lang = lang
    document.documentElement.dir = dir
  }, [lang, dir])
  const t = (k: Key) => dict[k]?.[lang] ?? String(k)
  const bi = (b?: Bi | null) => (b ? b[lang] || b.en : '')
  return <I18nContext.Provider value={{ lang, setLang, t, bi, dir }}>{children}</I18nContext.Provider>
}

export function useI18n() {
  const ctx = useContext(I18nContext)
  if (!ctx) throw new Error('useI18n outside provider')
  return ctx
}

export function tk(prefix: string, key: string): Key {
  return `${prefix}${key}` as Key
}
