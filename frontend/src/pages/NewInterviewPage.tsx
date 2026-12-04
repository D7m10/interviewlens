import { ArrowLeft, ArrowRight, Save } from 'lucide-react'
import { useEffect, useState, type ReactNode } from 'react'
import { createInterview, getTemplates, saveTemplate } from '../api'
import QuestionsEditor, { cleanQuestions, emptyQuestion } from '../components/QuestionsEditor'
import { tk, useI18n } from '../i18n'
import { navigate } from '../nav'
import type { QuestionDef, Template } from '../types'

function Section({ n, title, hint, children, aside }: { n: number; title: string; hint?: string; children: ReactNode; aside?: ReactNode }) {
return (
  <section className="grid gap-x-8 gap-y-3 border-t border-ink-700 py-6 md:grid-cols-[200px_1fr]">
    <div>
      <h2 className="flex items-baseline gap-2 text-[14px] font-semibold text-slate-100"><span className="num text-slate-500">{n}</span><span>{title}</span></h2>
      {hint && <p className="mt-1 text-[12px] text-slate-500">{hint}</p>}
      {aside}
    </div>
    <div className="min-w-0 space-y-4">{children}</div>
  </section>
)
}

export default function NewInterviewPage() {
  const { t } = useI18n()
  const [jobTitle, setJobTitle] = useState('')
  const [language, setLanguage] = useState<'auto' | 'ar' | 'en'>('auto')
  const [candidate, setCandidate] = useState('')
  const [criteria, setCriteria] = useState('')
  const [questions, setQuestions] = useState<QuestionDef[]>([emptyQuestion()])
  const [consent, setConsent] = useState(false)
  const [templates, setTemplates] = useState<Template[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [info, setInfo] = useState<string | null>(null)

  useEffect(() => { getTemplates().then(setTemplates).catch(() => {}) }, [])

  const clean = cleanQuestions(questions)
  const valid = jobTitle.trim() && clean.length > 0 && consent

  function loadTemplate(id: string) {
    const tpl = templates.find((x) => x.id === id)
    if (!tpl) return
    setQuestions(tpl.questions.map((q) => ({ text: q.text, type: q.type, expected_points: [...q.expected_points] })))
    if (!jobTitle.trim() && tpl.job_title) setJobTitle(tpl.job_title)
  }

  async function onSaveTemplate() {
    const name = prompt(t('templateName'), jobTitle || 'Template')
    if (!name) return
    try {
      const tpl = await saveTemplate({ name, job_title: jobTitle, questions: clean })
      setTemplates((x) => [...x, tpl])
      setInfo(t('templateSaved'))
    } catch (e) { setError((e as Error).message) }
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    if (!valid) { if (!consent) setError(t('consentRequired')); return }
    setBusy(true); setError(null)
    try {
      const { interview_id } = await createInterview({
        job_title: jobTitle.trim(), language, candidate_label: candidate.trim() || 'Candidate', criteria, questions: clean, consent,
      })
      navigate(`#/upload/${interview_id}`)
    } catch (err) {
      setError((err as Error).message)
      setBusy(false)
    }
  }

  const field = 'mt-1.5 w-full rounded-md border border-ink-700 bg-ink-900 px-2.5 py-1.5 text-[13.5px] outline-none focus:border-cyan-400'
  const lbl = 'block text-[13px] font-medium text-slate-200'
  return (
    <form onSubmit={submit} className="mx-auto max-w-3xl">
      <div className="flex items-center justify-between pb-5">
        <h1 className="text-[22px] font-semibold tracking-tight">{t('createTitle')}</h1>
        <button type="button" className="btn-ghost" onClick={() => navigate('#/')}><ArrowLeft size={14} className="rtl:rotate-180" />{t('back')}</button>
      </div>

      <Section n={1} title={t('sectionJob')}>
        <label className={lbl}>{t('jobTitle')} <span className="text-rose-300">*</span>
          <input required value={jobTitle} onChange={(e) => setJobTitle(e.target.value)} dir="auto" className={field} />
        </label>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className={lbl}>{t('interviewLanguage')}
            <select value={language} onChange={(e) => setLanguage(e.target.value as 'auto' | 'ar' | 'en')} className={field}>
              {(['auto', 'ar', 'en'] as const).map((l) => <option key={l} value={l}>{t(tk('lang_', l))}</option>)}
            </select>
          </label>
          <label className={lbl}>{t('candidateLabel')}
            <input value={candidate} onChange={(e) => setCandidate(e.target.value)} dir="auto" placeholder="Candidate A" className={field} />
            <span className="mt-1 block text-[12px] font-normal text-slate-500">{t('candidateLabelHint')}</span>
          </label>
        </div>
        <label className={lbl}>{t('criteria')}
          <textarea rows={2} value={criteria} onChange={(e) => setCriteria(e.target.value)} dir="auto" className={field} />
        </label>
      </Section>

      <Section n={2} title={t('questions')} hint={t('questionsHint')}
        aside={(
          <div className="mt-3 flex flex-col items-start gap-2">
            {templates.length > 0 && (
              <select defaultValue="" onChange={(e) => { loadTemplate(e.target.value); e.target.value = '' }}
                className="h-8 w-full rounded-md border border-ink-700 bg-ink-900 px-2 text-[12.5px] text-slate-200" aria-label={t('template')}>
                <option value="" disabled>{t('loadTemplate')}</option>
                {templates.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
              </select>
            )}
            <button type="button" className="btn-ghost !h-7 text-[12px]" disabled={!clean.length} onClick={onSaveTemplate}><Save size={13} />{t('saveTemplate')}</button>
          </div>
        )}>
        <QuestionsEditor value={questions} onChange={setQuestions} />
      </Section>

      <Section n={3} title={t('sectionConsent')}>
        <label className="flex cursor-pointer items-start gap-3 text-[13.5px]">
          <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-0.5 h-4 w-4 accent-cyan-500" />
          <span>{t('consent')} <span className="text-rose-300">*</span></span>
        </label>
        {error && <p className="rounded-md border border-rose-500/30 bg-rose-500/5 p-2 text-[13px] text-rose-200">{error}</p>}
        {info && <p className="text-[13px] text-cyan-300">{info}</p>}
      </Section>

      <div className="flex justify-end border-t border-ink-700 pt-5">
        <button type="submit" className="btn-primary" disabled={!valid || busy}>{t('continueUpload')}<ArrowRight size={14} className="rtl:rotate-180" /></button>
      </div>
    </form>
  )
}