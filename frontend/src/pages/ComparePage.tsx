import { useEffect, useState } from 'react'
import { getReport, mmss } from '../api'
import { MATCH_CHIP, POINT_ICON } from '../format'
import { tk, useI18n } from '../i18n'
import { navigate } from '../nav'
import type { EnteredQuestion, Question, Report } from '../types'

/** Two interviews of the same job side by side, per question. Deliberately no totals, scores or ranking. */
export default function ComparePage({ a, b }: { a: string; b: string }) {
  const { t } = useI18n()
  const [reports, setReports] = useState<[Report, Report] | null>(null)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    Promise.all([getReport(a), getReport(b)]).then((r) => setReports(r as [Report, Report])).catch((e) => setError(e.message))
  }, [a, b])

  if (error) return <p className="text-rose-200">{error}</p>
  if (!reports) return <p className="py-20 text-center text-slate-400">{t('loading')}</p>
  const [ra, rb] = reports
  // Rows: entered questions of A, matched in B by id, then by identical text (same template).
  const rows = ra.entered_questions.map((ea) => {
    const eb = rb.entered_questions.find((x) => x.id === ea.id)
      ?? rb.entered_questions.find((x) => x.text.trim().toLowerCase() === ea.text.trim().toLowerCase())
    return { text: ea.text, ea, eb }
  })
  rb.entered_questions.forEach((eb) => {
    if (!rows.some((r) => r.eb === eb)) rows.push({ text: eb.text, ea: undefined as unknown as EnteredQuestion, eb })
  })

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className="text-xs text-slate-400" dir="auto">{ra.interview?.job_title}</div>
          <h1 className="text-[22px] font-semibold tracking-tight">{t('compareTitle')}</h1>
          <p className="text-sm text-slate-400">{t('compareNote')}</p>
        </div>
        <button className="btn-ghost" onClick={() => navigate('#/')}>{t('back')}</button>
      </div>
      <div className="grid grid-cols-[minmax(0,1fr)_minmax(0,1fr)] gap-3">
        {[ra, rb].map((r, i) => (
          <button key={i} onClick={() => navigate(`#/report/${r.job_id}`)} className="panel p-3 text-start hover:border-cyan-500/60">
            <div className="font-semibold" dir="auto">{r.interview?.candidate_label}</div>
            <div className="num text-xs text-slate-400">{mmss(r.duration_s)}</div>
          </button>
        ))}
      </div>
      {rows.map((row, k) => (
        <section key={k} className="panel p-4">
          <h3 className="mb-3 font-semibold" dir="auto"><span className="text-cyan-300">Q{k + 1}.</span> {row.text}</h3>
          <div className="grid grid-cols-[minmax(0,1fr)_minmax(0,1fr)] gap-3">
            <Side report={ra} e={row.ea} />
            <Side report={rb} e={row.eb} />
          </div>
        </section>
      ))}
    </div>
  )
}

function Side({ report, e }: { report: Report; e?: EnteredQuestion }) {
  const { t } = useI18n()
  const q: Question | null = e && e.segment_index != null ? report.questions[e.segment_index] : null
  const status = q ? q.match_status : 'not_detected'
  return (
    <div className="rounded-xl border border-ink-700 bg-ink-850/60 p-3 text-sm">
      <span className={`chip ${MATCH_CHIP[status]}`}>{t(tk('match_', status))}</span>
      {q?.content?.summary && <p className="mt-2 text-slate-300" dir="auto">{q.content.summary}</p>}
      {(q?.content?.points ?? []).length > 0 && (
        <ul className="mt-2 space-y-1">
          {q!.content.points!.map((p, i) => (
            <li key={i} className="flex items-start gap-2">
              <span className={`mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full text-[10px] font-bold ${POINT_ICON[p.status].cls}`}>{POINT_ICON[p.status].icon}</span>
              <span dir="auto">{p.point}{p.time_s != null && <span className="num ms-1 text-xs text-slate-500">{mmss(p.time_s)}</span>}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
