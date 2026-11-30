import { mmss } from '../api'
import { fmtMetric, MATCH_CHIP, POINT_ICON } from '../format'
import { tk, useI18n } from '../i18n'
import { noteKey, type Notes, type Question, type Report } from '../types'
import type { Playback } from '../usePlayback'

type Item = { kind: 'entered'; order: number; text: string; type: string; q: Question | null; id: string }
  | { kind: 'additional'; q: Question }

/** Cards in the order the company entered the questions, then additional questions. */
export function orderedItems(report: Report): Item[] {
  const items: Item[] = report.entered_questions.map((e) => ({
    kind: 'entered', order: e.order, text: e.text, type: e.type, id: e.id,
    q: e.segment_index != null ? report.questions[e.segment_index] ?? null : null,
  }))
  const used = new Set(report.entered_questions.map((e) => e.segment_index))
  report.questions.filter((q) => !used.has(q.index)).forEach((q) => items.push({ kind: 'additional', q }))
  return items
}

export default function QuestionCards({ report, pb, notes, setNote }: {
  report: Report; pb: Playback; notes: Notes; setNote: (key: string, value: string) => void
}) {
  const { t, bi } = useI18n()
  return (
    <div className="space-y-4">
      {orderedItems(report).map((it) => {
        const q = it.q
        const active = q && pb.time >= q.q_start && pb.time <= q.a_end
        const status = it.kind === 'entered' && !q ? 'not_detected' : q!.match_status
        const obs = q ? report.observations.find((o) => o.question_index === q.index) : undefined
        const key = it.kind === 'entered' ? it.id : noteKey(q!)
        const title = it.kind === 'entered' ? it.text : (q!.question_title || q!.question_text)
        const points = q?.content?.points ?? []
        return (
          <article key={key} data-testid="question-card"
            className={`rounded-xl border border-ink-700 bg-ink-850/60 p-4 transition ${active ? 'ring-1 ring-cyan-400/60' : ''}`}>
            <header className="flex flex-wrap items-start gap-2">
              <span className="mt-0.5 font-bold text-cyan-300">{it.kind === 'entered' ? `Q${it.order + 1}` : '+'}</span>
              <h4 className="min-w-0 flex-1 font-semibold leading-snug" dir="auto">{title}</h4>
              {q && <button onClick={() => pb.seek(q.q_start)} className="num rounded-md bg-cyan-500/15 px-2 py-0.5 text-sm font-bold text-cyan-300 hover:bg-cyan-500/30">{mmss(q.q_start)}</button>}
            </header>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {it.kind === 'additional'
                ? <span className="chip bg-slate-500/20 text-slate-300" title={t('additionalHint')}>{t('additionalQuestion')}</span>
                : <span className="chip bg-ink-700 text-slate-300">{t(tk('type_', it.type))}</span>}
              <span className={`chip ${MATCH_CHIP[status]}`}>{t(tk('match_', status))}</span>
              {q && q.points_total > 0 && <span className="chip num bg-ink-700 text-slate-200">{t('colPoints')}: {q.points_covered}/{q.points_total}</span>}
              {q?.content && (obs?.content_flags ?? []).filter((f) => !f.startsWith('answered') && f !== 'points_missing').map((f) =>
                <span key={f} className="chip bg-ink-700 text-slate-300">{t(tk('flag_', f))}</span>)}
            </div>

            {!q && <p className="mt-3 text-sm text-slate-400">{t('notDetectedHint')}</p>}

            {q && q.spoken_text && it.kind === 'entered' && q.spoken_text.trim() !== title.trim() && (
              <p className="mt-2 text-xs text-slate-500" dir="auto">🎙 “{q.spoken_text}”</p>
            )}

            {q?.content?.summary && (
              <div className="mt-3">
                <div className="text-xs font-medium text-slate-400">{q.content.summary_source === 'excerpt' ? t('answerOpening') : t('answerSummary')}</div>
                <p className="mt-1 text-sm leading-relaxed text-slate-200" dir="auto">{q.content.summary}</p>
              </div>
            )}

            {points.length > 0 && (
              <div className="mt-3">
                <div className="text-xs font-medium text-slate-400">{t('expectedCoverage')}</div>
                <ul className="mt-1.5 space-y-1.5">
                  {points.map((p, k) => (
                    <li key={k} className="flex items-start gap-2 text-sm">
                      <span className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-xs font-bold ${POINT_ICON[p.status].cls}`}
                        aria-label={t(tk('pt_', p.status))}>{POINT_ICON[p.status].icon}</span>
                      <div className="min-w-0 flex-1">
                        <span dir="auto">{p.point}</span>
                        <span className="ms-2 text-xs text-slate-500">({t(tk('pt_', p.status))})</span>
                        {p.time_s != null && (
                          <button onClick={() => pb.seek(p.time_s!)} className="mt-0.5 block text-start text-xs text-cyan-300 hover:underline">
                            <span className="num me-1 font-semibold">{mmss(p.time_s)}</span><span dir="auto">“{p.quote}”</span>
                          </button>
                        )}
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {q && (
              <div className="mt-3">
                <div className="text-xs font-medium text-slate-400">{t('behavior')}</div>
                {obs && obs.evidence.length > 0 ? (
                  <>
                    <p className="mt-1 text-sm text-slate-300">{bi(obs.text)}</p>
                    <div className="mt-2 overflow-hidden rounded-lg border border-ink-700 text-xs">
                      <div className="grid grid-cols-[1.6fr_1fr_1fr] bg-ink-800 px-3 py-1.5 text-slate-400">
                        <span>{t('evidence')}</span><span>{t('value')}</span><span>{t('baseline')}</span>
                      </div>
                      {obs.evidence.map((e) => (
                        <div key={e.metric} className="grid grid-cols-[1.6fr_1fr_1fr] border-t border-ink-700/70 px-3 py-1.5">
                          <span className="text-slate-300">{bi(report.metric_specs[e.metric]?.name) || e.metric}</span>
                          <span className="num font-semibold text-amber-200">{fmtMetric(e.metric, e.value)} {e.direction === 'higher' ? '↑' : '↓'}</span>
                          <span className="num text-slate-400">{fmtMetric(e.metric, e.baseline)}</span>
                        </div>
                      ))}
                    </div>
                    <button onClick={() => pb.seek(obs.timestamp_s)} className="mt-2 text-xs text-cyan-300 hover:underline">⏵ {t('jump')} <span className="num">{obs.timestamp}</span></button>
                  </>
                ) : <p className="mt-1 text-sm text-slate-500">{t('noBehaviorChange')}</p>}
              </div>
            )}

            <label className="mt-3 block text-xs text-slate-400">{t('yourNote')}
              <textarea rows={2} dir="auto" value={notes.per_question[key] ?? ''} onChange={(e) => setNote(key, e.target.value)}
                className="mt-1 w-full rounded-lg border border-ink-600 bg-ink-900 px-2 py-1.5 text-sm text-slate-100 outline-none focus:border-cyan-400" />
            </label>

            {q && <button onClick={() => pb.seek(q.a_start)} className="btn-ghost mt-3 !px-3 !py-1.5 text-xs">⏵ {t('jumpToAnswer')}</button>}
          </article>
        )
      })}
    </div>
  )
}
