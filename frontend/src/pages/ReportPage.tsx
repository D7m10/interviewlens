import { useCallback, useEffect, useState } from 'react'
import { deleteJob, exportUrl, getReport, mmss } from '../api'
import { PerQuestionTrend, StartVsEnd, TrendStatements, TypeBreakdown } from '../components/Charts'
import ObservationCards from '../components/ObservationCards'
import Player from '../components/Player'
import QuestionTable from '../components/QuestionTable'
import SegmentEditor from '../components/SegmentEditor'
import Timeline from '../components/Timeline'
import Tips from '../components/Tips'
import Transcript from '../components/Transcript'
import { tk, useI18n, type Key } from '../i18n'
import { navigate } from '../nav'
import type { Report } from '../types'
import { usePlayback } from '../usePlayback'

const TABS: Key[] = ['observations', 'perQuestion', 'changeAcross', 'tips']

export default function ReportPage({ jobId }: { jobId: string }) {
  const { t, bi, lang } = useI18n()
  const [report, setReport] = useState<Report | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [tab, setTab] = useState<Key>('observations')
  const [editing, setEditing] = useState(false)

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
  return <ReportView report={report} jobId={jobId} tab={tab} setTab={setTab} editing={editing} setEditing={setEditing}
    onReload={load} t={t} bi={bi} lang={lang} />
}

function ReportView({ report, jobId, tab, setTab, editing, setEditing, onReload, t, bi, lang }: {
  report: Report; jobId: string; tab: Key; setTab: (k: Key) => void; editing: boolean; setEditing: (b: boolean) => void
  onReload: () => void; t: (k: Key) => string; bi: (b: any) => string; lang: string
}) {
  const pb = usePlayback(report.media_url, report.duration_s)
  const isDemo = jobId === 'demo'

  // When there are no questions, open the editor straight away so the user can mark them.
  useEffect(() => { if (!report.questions.length && !isDemo) setEditing(true) }, [report.questions.length, isDemo, setEditing])

  async function onDelete() {
    if (!confirm(t('deleteConfirm'))) return
    await deleteJob(jobId)
    navigate('#/')
  }

  const counts: Record<string, number> = {
    observations: report.observations.length, tips: report.tips.length, perQuestion: report.questions.length,
  }

  return (
    <div className="space-y-4">
      {report.is_sample && (
        <div className="rounded-xl border border-cyan-500/40 bg-cyan-500/10 px-4 py-2 text-sm text-cyan-100">🧪 {t('sampleBanner')}</div>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <div className="min-w-0 flex-1">
          <h1 className="truncate text-xl font-bold">{report.filename || 'Interview'}</h1>
          <div className="mt-1 flex flex-wrap gap-2 text-xs text-slate-400">
            <span className="chip bg-ink-800 num">{t('duration')}: {mmss(report.duration_s)}</span>
            <span className="chip bg-ink-800">{report.questions.length} {t('questionsCount')}</span>
            <span className="chip bg-ink-800">{t(tk('source_', report.analysis_source))}</span>
            {report.language && <span className="chip bg-ink-800 uppercase">{report.language}</span>}
          </div>
        </div>
        <a className="btn-ghost" href={exportUrl(jobId, lang)} download>⤓ {t('exportReport')}</a>
        {!isDemo && <button className="btn-ghost" onClick={() => setEditing(!editing)}>✎ {t('editSegments')}</button>}
        {!isDemo && <button className="btn-danger" onClick={onDelete}>🗑 {t('deleteData')}</button>}
      </div>

      {report.warnings.length > 0 && (
        <div className="rounded-xl border border-amber-400/40 bg-amber-400/10 px-4 py-3 text-sm text-amber-100">
          <div className="mb-1 font-semibold">{t('warnings')}</div>
          <ul className="list-disc space-y-0.5 ps-5">{report.warnings.map((w) => <li key={w.code}>{bi(w.text)}</li>)}</ul>
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
        <div className="space-y-4 lg:sticky lg:top-20 lg:self-start">
          <Player report={report} pb={pb} />
          <Timeline report={report} pb={pb} />
          <Transcript words={report.transcript.words} questions={report.questions} pb={pb} />
        </div>

        <section className="panel flex min-h-[60vh] flex-col p-0">
          {editing ? (
            <div className="p-4">
              <h2 className="panel-title mb-3">✎ {t('editSegments')}</h2>
              <SegmentEditor report={report} pb={pb} onCancel={() => setEditing(false)}
                onDone={() => { setEditing(false); onReload() }} />
            </div>
          ) : (
            <>
              <nav className="flex gap-1 overflow-x-auto border-b border-ink-700 p-2">
                {TABS.map((k) => (
                  <button key={k} onClick={() => setTab(k)}
                    className={`flex shrink-0 items-center gap-1.5 rounded-lg px-3 py-2 text-sm transition ${
                      tab === k ? 'bg-cyan-500/15 font-semibold text-cyan-200' : 'text-slate-400 hover:text-slate-200'}`}>
                    {t(k)}
                    {counts[k] != null && <span className="num rounded-full bg-ink-700 px-1.5 text-[10px]">{counts[k]}</span>}
                  </button>
                ))}
              </nav>
              <div className="flex-1 overflow-y-auto p-4 lg:max-h-[calc(100vh-14rem)]">
                {tab === 'observations' && <ObservationCards report={report} pb={pb} />}
                {tab === 'perQuestion' && <QuestionTable report={report} pb={pb} />}
                {tab === 'changeAcross' && (
                  <div className="space-y-6">
                    <TrendStatements report={report} />
                    <div><h3 className="panel-title mb-2">{t('perQuestionTrend')}</h3><PerQuestionTrend report={report} pb={pb} /></div>
                    <div><h3 className="panel-title mb-2">{t('startVsEnd')}</h3><StartVsEnd report={report} /></div>
                    <TypeBreakdown report={report} />
                  </div>
                )}
                {tab === 'tips' && <Tips report={report} pb={pb} />}
              </div>
            </>
          )}
        </section>
      </div>
    </div>
  )
}
