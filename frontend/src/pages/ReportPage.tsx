import { AlertTriangle, ChevronDown, Download, FlaskConical, Info, ListOrdered, PencilLine, ScanSearch, Trash2 } from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { deleteJob, exportUrl, getInterview, getNotes, getPositions, getReport, mmss, putNotes, putQuestions, waitForDone } from '../api'
import { ChangesTab } from '../components/Charts'
import { ConfirmDialog, toast } from '../components/Dialogs'
import NotesPanel from '../components/NotesPanel'
import Player from '../components/Player'
import QuestionCards from '../components/QuestionCards'
import QuestionsEditor, { cleanQuestions } from '../components/QuestionsEditor'
import QuestionTable from '../components/QuestionTable'
import SegmentEditor from '../components/SegmentEditor'
import Timeline from '../components/Timeline'
import Tips from '../components/Tips'
import Transcript, { type Focus } from '../components/Transcript'
import { questionLabels } from '../format'
import { tk, useI18n, type Key } from '../i18n'
import { navigate } from '../nav'
import type { Notes, PositionInterview, Question, QuestionDef, Report } from '../types'
import { usePlayback } from '../usePlayback'

const TABS = ['questions', 'overview', 'changes', 'followups', 'notes'] as const
type Tab = typeof TABS[number]
const EMPTY_NOTES: Notes = { general: '', per_question: {}, decision: null }
const DEMO_NOTES_KEY = 'il.demo.notes'

export default function ReportPage({ jobId }: { jobId: string }) {
  const { t } = useI18n()
  const [report, setReport] = useState<Report | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(() => {
    getReport(jobId).then((r) => { setReport(r); setError(null) }).catch((e) => setError(e.message))
  }, [jobId])
  useEffect(load, [load])

  if (error) return (
    <div className="panel mx-auto max-w-lg p-6 text-center">
      <p className="text-rose-200">{t('notFound')} <span className="text-slate-400">({error})</span></p>
      <button className="btn-primary mt-4" onClick={() => navigate('#/')}>{t('home')}</button>
    </div>
  )
  if (!report) return <p className="py-20 text-center text-slate-400">{t('loading')}</p>
  return <ReportView report={report} jobId={jobId} onReload={load} />
}

function useNotes(jobId: string, isDemo: boolean, hasInterview: boolean) {
  const [notes, setNotes] = useState<Notes>(EMPTY_NOTES)
  const [saveState, setSaveState] = useState<'idle' | 'saving' | 'saved' | 'error'>('idle')
  const timer = useRef<number | undefined>(undefined)
  const loaded = useRef(false)

  useEffect(() => {
    if (isDemo) {
      try { setNotes({ ...EMPTY_NOTES, ...JSON.parse(localStorage.getItem(DEMO_NOTES_KEY) || '{}') }) } catch { /* ignore */ }
      loaded.current = true
    } else if (hasInterview) {
      getNotes(jobId).then((n) => { setNotes(n); loaded.current = true }).catch(() => { loaded.current = true })
    }
  }, [jobId, isDemo, hasInterview])

  const update = useCallback((n: Notes) => {
    setNotes(n)
    if (!loaded.current) return
    setSaveState('saving')
    window.clearTimeout(timer.current)
    timer.current = window.setTimeout(() => {
      if (isDemo) { localStorage.setItem(DEMO_NOTES_KEY, JSON.stringify(n)); setSaveState('saved'); return }
      putNotes(jobId, n).then(() => setSaveState('saved')).catch(() => setSaveState('error'))
    }, 700)
  }, [jobId, isDemo])
  return { notes, update, saveState }
}

function ReportView({ report, jobId, onReload }: { report: Report; jobId: string; onReload: () => void }) {
  const { t, bi, lang } = useI18n()
  const pb = usePlayback(report.media_url, report.duration_s)
  const isDemo = jobId === 'demo'
  const [tab, setTab] = useState<Tab>('questions')
  const [mode, setMode] = useState<'view' | 'segments' | 'questions'>('view')
  const { notes, update, saveState } = useNotes(jobId, isDemo, Boolean(report.interview))
  const [peers, setPeers] = useState<PositionInterview[]>([])
  const [focus, setFocus] = useState<Focus>(null)
  const labels = useMemo(() => questionLabels(report, lang), [report, lang])
  const review = report.questions.filter((q) => q.needs_review)
  const onReview = (q: Question) => {
    setFocus({ q_start: q.q_start, q_end: q.q_end, a_start: q.a_start, a_end: q.a_end })
    pb.seek(q.q_start)
    setTab('questions')
    window.setTimeout(() => document.getElementById(`qcard-${q.index}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' }), 50)
  }

  useEffect(() => { if (!report.questions.length && !isDemo) setMode('segments') }, [report.questions.length, isDemo])
  useEffect(() => {
    if (isDemo || !report.interview) return
    getPositions().then((ps) => {
      const p = ps.find((x) => x.job_title.toLowerCase() === report.interview!.job_title.toLowerCase())
      setPeers((p?.interviews ?? []).filter((i) => i.id !== jobId && i.stage === 'done'))
    }).catch(() => {})
  }, [isDemo, report.interview, jobId])

  const [askDelete, setAskDelete] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [delError, setDelError] = useState<string | null>(null)
  async function onDelete() {
    setDeleting(true); setDelError(null)
    try {
      await deleteJob(jobId)
      toast(t('deleted'))
      navigate('#/')
    } catch (e) { setDelError((e as Error).message) } finally { setDeleting(false) }
  }

  const setNote = (key: string, value: string) => update({ ...notes, per_question: { ...notes.per_question, [key]: value } })
  const iv = report.interview
  const counts: Partial<Record<Tab, number>> = { questions: report.entered_questions.length || report.questions.length, followups: report.tips.length }

  return (
    <div className="space-y-4">
      {report.is_sample && (
        <p className="flex items-center gap-2 text-[12px] text-slate-500"><FlaskConical size={13} />{t('sampleBanner')}</p>
      )}

      <div className="flex flex-wrap items-end gap-3 border-b border-ink-700 pb-4">
        <div className="min-w-0 flex-1">
          {iv && <div className="text-[12px] text-slate-500" dir="auto">{iv.job_title}</div>}
          <h1 className="truncate text-[20px] font-semibold tracking-tight" dir="auto">{iv?.candidate_label || report.filename || 'Interview'}</h1>
          <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-[12px] text-slate-500">
            <span>{t('duration')} <span className="num text-slate-300">{mmss(report.duration_s)}</span></span>
            <span>{report.questions.length} {t('questionsCount')}</span>
            <span>{t(tk('source_', report.analysis_source))}</span>
            {report.language && <span className="uppercase">{report.language}</span>}
            {notes.decision && <span className="font-medium text-cyan-300">{t(tk('dec_', notes.decision))}</span>}
          </div>
        </div>
        {peers.length > 0 && (
          <select defaultValue="" aria-label={t('compareWith')} onChange={(e) => e.target.value && navigate(`#/compare/${jobId}/${e.target.value}`)}
            className="h-8 rounded-md border border-ink-700 bg-ink-900 px-2 text-[13px] text-slate-200">
            <option value="" disabled>{t('compareWith')}</option>
            {peers.map((p) => <option key={p.id} value={p.id}>{p.candidate_label}</option>)}
          </select>
        )}
        <a className="btn-ghost" href={exportUrl(jobId, lang)} download><Download size={14} />{t('exportReport')}</a>
        {!isDemo && <button className="btn-ghost" onClick={() => setMode(mode === 'segments' ? 'view' : 'segments')}><PencilLine size={14} />{t('editSegments')}</button>}
        {!isDemo && iv && <button className="btn-ghost" onClick={() => setMode(mode === 'questions' ? 'view' : 'questions')}><ListOrdered size={14} />{t('editQuestions')}</button>}
        {!isDemo && <button className="btn-danger" onClick={() => { setDelError(null); setAskDelete(true) }}><Trash2 size={14} />{t('deleteData')}</button>}
      </div>

      {review.length > 0 && (
        <div className="flex flex-wrap items-center gap-3 rounded-md border border-amber-400/50 bg-amber-400/[0.07] px-3 py-2 text-[13px] text-amber-50" data-testid="review-banner">
          <AlertTriangle size={15} className="shrink-0 text-amber-300" />
          <span className="min-w-0 flex-1"><b className="num">{review.length}</b> {t('reviewBanner')}</span>
          <button className="btn-ghost !h-7 text-[12px]" onClick={() => onReview(review[0])}><ScanSearch size={13} />{t('reviewFirst')}</button>
        </div>
      )}

      {(report.warnings.length > 0 || (report.speaker_roles_verified === false && report.entered_questions.length > 0)) && (
        <details className="group rounded-md border border-ink-700 bg-ink-900 text-[13px]">
          <summary className="flex cursor-pointer select-none items-center gap-2 px-3 py-2 text-slate-400">
            <Info size={14} />{t('warnings')} <span className="num text-slate-500">({report.warnings.length})</span>
            <ChevronDown size={14} className="ms-auto transition group-open:rotate-180" />
          </summary>
          <ul className="space-y-1 border-t border-ink-700 px-3 py-2 text-slate-400">
            {report.warnings.map((w) => <li key={w.code}>{bi(w.text)}</li>)}
            {report.speaker_roles_verified === false && report.entered_questions.length > 0 && <li>{t('speakerUnverified')}</li>}
          </ul>
        </details>
      )}

      <div className="grid gap-4 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
        <div className="space-y-4 lg:sticky lg:top-20 lg:self-start">
          <Player report={report} pb={pb} />
          <Timeline report={report} pb={pb} />
          <Transcript words={report.transcript.words} questions={report.questions} labels={labels} pb={pb} focus={focus} />
        </div>

        <section className="panel flex min-h-[60vh] flex-col p-0">
          {mode === 'segments' ? (
            <div className="p-4">
              <h2 className="panel-title mb-3">{t('editSegments')}</h2>
              <SegmentEditor report={report} pb={pb} onCancel={() => setMode('view')} onDone={() => { setMode('view'); onReload() }} />
            </div>
          ) : mode === 'questions' ? (
            <EditQuestions jobId={jobId} onCancel={() => setMode('view')} onDone={() => { setMode('view'); onReload() }} />
          ) : (
            <>
              <nav className="flex gap-4 overflow-x-auto border-b border-ink-700 px-4">
                {TABS.map((k) => (
                  <button key={k} onClick={() => setTab(k)}
                    className={`-mb-px flex shrink-0 items-center gap-1.5 border-b-2 py-2.5 text-[13px] transition-colors ${
                      tab === k ? 'border-cyan-500 font-medium text-slate-100' : 'border-transparent text-slate-400 hover:text-slate-100'}`}>
                    {t(`tab_${k}` as Key)}
                    {counts[k] != null && <span className="num text-[11px] text-slate-500">{counts[k]}</span>}
                  </button>
                ))}
              </nav>
              <div className="flex-1 overflow-y-auto p-4 lg:max-h-[calc(100vh-14rem)]">
                {tab === 'questions' && <QuestionCards report={report} pb={pb} notes={notes} setNote={setNote} onReview={onReview}
                  onEditBounds={() => setMode('segments')} />}
                {tab === 'overview' && <QuestionTable report={report} pb={pb} />}
                {tab === 'changes' && <ChangesTab report={report} pb={pb} />}
                {tab === 'followups' && <Tips report={report} pb={pb} />}
                {tab === 'notes' && <NotesPanel notes={notes} onChange={update} saveState={saveState} isDemo={isDemo} />}
              </div>
            </>
          )}
        </section>
      </div>
      <ConfirmDialog open={askDelete} title={t('deleteTitle')} body={t('deleteBody')} confirmLabel={t('deleteDo')}
        busy={deleting} error={delError} onConfirm={onDelete} onClose={() => setAskDelete(false)} />
    </div>
  )
}

function EditQuestions({ jobId, onCancel, onDone }: { jobId: string; onCancel: () => void; onDone: () => void }) {
  const { t } = useI18n()
  const [qs, setQs] = useState<QuestionDef[] | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => { getInterview(jobId).then((iv) => setQs(iv.questions)).catch((e) => setError(e.message)) }, [jobId])

  async function save() {
    if (!qs) return
    setBusy(true); setError(null)
    try {
      const r = await putQuestions(jobId, cleanQuestions(qs))
      if (r.realigning) await waitForDone(jobId)
      onDone()
    } catch (e) { setError((e as Error).message) } finally { setBusy(false) }
  }
  return (
    <div className="space-y-3 p-4">
      <h2 className="panel-title">{t('editQuestions')}</h2>
      <p className="text-xs text-slate-400">{t('editQuestionsHint')}</p>
      {qs ? <QuestionsEditor value={qs} onChange={setQs} /> : <p className="text-slate-400">{t('loading')}</p>}
      <div className="flex justify-end gap-2">
        <button className="btn-ghost" onClick={onCancel} disabled={busy}>{t('cancel')}</button>
        <button className="btn-primary" onClick={save} disabled={busy || !qs || !cleanQuestions(qs).length}>{busy ? t('recomputing') : t('save')}</button>
      </div>
      {error && <p className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-2 text-sm text-rose-200">{error}</p>}
    </div>
  )
}
