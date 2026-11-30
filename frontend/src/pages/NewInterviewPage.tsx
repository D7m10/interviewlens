import { useEffect, useState } from 'react'
import { createInterview, getTemplates, saveTemplate } from '../api'
import QuestionsEditor, { cleanQuestions, emptyQuestion } from '../components/QuestionsEditor'
import { tk, useI18n } from '../i18n'
import { navigate } from '../nav'
import type { QuestionDef, Template } from '../types'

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

  const field = 'mt-1 w-full rounded-lg border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-slate-100 outline-none focus:border-cyan-400'
  return (
    <form onSubmit={submit} className="mx-auto max-w-4xl space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">{t('createTitle')}</h1>
        <button type="button" className="btn-ghost" onClick={() => navigate('#/')}>{t('back')}</button>
      </div>

      <section className="panel grid gap-4 p-5 md:grid-cols-2">
        <label className="text-sm text-slate-300">{t('jobTitle')} *
          <input required value={jobTitle} onChange={(e) => setJobTitle(e.target.value)} dir="auto" className={field} />
        </label>
        <label className="text-sm text-slate-300">{t('interviewLanguage')}
          <select value={language} onChange={(e) => setLanguage(e.target.value as 'auto' | 'ar' | 'en')} className={field}>
            {(['auto', 'ar', 'en'] as const).map((l) => <option key={l} value={l}>{t(tk('lang_', l))}</option>)}
          </select>
        </label>
        <label className="text-sm text-slate-300">{t('candidateLabel')}
          <input value={candidate} onChange={(e) => setCandidate(e.target.value)} dir="auto" placeholder="Candidate A" className={field} />
          <span className="mt-1 block text-xs text-slate-500">{t('candidateLabelHint')}</span>
        </label>
        <label className="text-sm text-slate-300">{t('criteria')}
          <textarea rows={2} value={criteria} onChange={(e) => setCriteria(e.target.value)} dir="auto" className={field} />
        </label>
      </section>

      <section className="panel p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="panel-title">{t('questions')}</h2>
            <p className="text-xs text-slate-400">{t('questionsHint')}</p>
          </div>
          <div className="flex flex-wrap gap-2">
            {templates.length > 0 && (
              <select defaultValue="" onChange={(e) => { loadTemplate(e.target.value); e.target.value = '' }}
                className="rounded-lg border border-ink-600 bg-ink-900 px-2 py-1.5 text-sm text-slate-200" aria-label={t('template')}>
                <option value="" disabled>{t('loadTemplate')}</option>
                {templates.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
              </select>
            )}
            <button type="button" className="btn-ghost !py-1.5" disabled={!clean.length} onClick={onSaveTemplate}>💾 {t('saveTemplate')}</button>
          </div>
        </div>
        <QuestionsEditor value={questions} onChange={setQuestions} />
      </section>

      <section className="panel space-y-4 p-5">
        <label className="flex cursor-pointer items-start gap-3 text-sm">
          <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-0.5 h-4 w-4 accent-cyan-500" />
          <span>{t('consent')} <span className="text-rose-300">*</span></span>
        </label>
        {error && <p className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-2 text-sm text-rose-200">{error}</p>}
        {info && <p className="text-sm text-cyan-300">{info}</p>}
        <div className="flex justify-end">
          <button type="submit" className="btn-primary" disabled={!valid || busy}>{t('continueUpload')} →</button>
        </div>
      </section>
    </form>
  )
}
