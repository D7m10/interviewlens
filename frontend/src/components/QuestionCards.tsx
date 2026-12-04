import { AlertTriangle, Check, CirclePlay, PencilLine, ScanSearch } from 'lucide-react'
import { mmss } from '../api'
import { fmtMetric, MATCH_COLOR, POINT_ICON } from '../format'
import { tk, useI18n } from '../i18n'
import { noteKey, type Notes, type Question, type Report } from '../types'
import type { Playback } from '../usePlayback'

type Item = { kind: 'entered'; order: number; text: string; type: string; q: Question | null; id: string }
  | { kind: 'additional'; q: Question }

/** Items in the order the company entered the questions, then additional questions. */
export function orderedItems(report: Report): Item[] {
  const items: Item[] = report.entered_questions.map((e) => ({
    kind: 'entered', order: e.order, text: e.text, type: e.type, id: e.id,
    q: e.segment_index != null ? report.questions[e.segment_index] ?? null : null,
  }))
  const used = new Set(report.entered_questions.map((e) => e.segment_index))
  report.questions.filter((q) => !used.has(q.index)).forEach((q) => items.push({ kind: 'additional', q }))
  return items
}

/** Match certainty, source and review state of a located question (never presented as certain when it is not). */
export function MatchInfoLine({ q }: { q: Question }) {
  const { t } = useI18n()
  const m = q.match
  if (!m || m.status === 'additional') return null
  const pct = m.confidence != null ? Math.round(m.confidence * 100) : null
  return (
    <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-[12px] text-slate-500">
      {m.status === 'needs_review' && (
        <span className="inline-flex items-center gap-1 font-medium text-amber-200"><AlertTriangle size={13} />{t('needsReview')}</span>
      )}
      {m.status === 'confirmed' && <span className="inline-flex items-center gap-1 text-slate-400"><Check size={13} />{t('matchConfirmed')}</span>}
      {m.status === 'manual' && <span className="inline-flex items-center gap-1 text-slate-400"><PencilLine size={13} />{t('matchManual')}</span>}
      {pct != null && m.status !== 'manual' && <span>{t('matchCertainty')} <span className="num font-medium text-slate-300">{pct}%</span></span>}
      {m.source && <span>· {t(tk('msrc_', m.source))}</span>}
      {m.out_of_order && <span className="text-amber-200">· {t('outOfOrder')}</span>}
      {m.disputed && <span className="text-amber-200">· {t('disputed')}</span>}
    </div>
  )
}

function Status({ status }: { status: string }) {
  const { t } = useI18n()
  return (
    <span className="inline-flex items-center gap-1.5 text-[12px] text-slate-300">
      <span className="dot" style={{ background: MATCH_COLOR[status] ?? MATCH_COLOR.not_detected }} />{t(tk('match_', status))}
    </span>
  )
}

const SECTION = 'text-[11.5px] font-medium uppercase tracking-wide text-slate-500'

export default function QuestionCards({ report, pb, notes, setNote, onReview, onEditBounds }: {
  report: Report; pb: Playback; notes: Notes; setNote: (key: string, value: string) => void
  onReview: (q: Question) => void; onEditBounds: () => void
}) {
  const { t, bi, lang } = useI18n()
  return (
    <div className="-mx-4 -my-4 divide-y divide-ink-700">
      {orderedItems(report).map((it) => {
        const q = it.q
        const active = q && pb.time >= q.q_start && pb.time <= q.a_end
        const status = it.kind === 'entered' && !q ? 'not_detected' : q!.match_status
        const obs = q ? report.observations.find((o) => o.question_index === q.index) : undefined
        const key = it.kind === 'entered' ? it.id : noteKey(q!)
        const title = it.kind === 'entered' ? it.text : (q!.question_title || q!.question_text)
        const points = q?.content?.points ?? []
        const flags = q?.content ? (obs?.content_flags ?? []).filter((f) => !f.startsWith('answered') && f !== 'points_missing' && f !== 'no_answer') : []
        return (
          <article key={key} data-testid="question-card" id={q ? `qcard-${q.index}` : undefined}
            className={`relative px-4 py-4 ${active ? 'bg-cyan-50/60' : ''} ${q?.needs_review ? 'bg-amber-400/[0.06]' : ''}`}>
            {q?.needs_review && <span className="absolute inset-y-0 start-0 w-[3px] bg-amber-400" />}
            <header className="flex items-start gap-3">
              <span className="num mt-0.5 w-7 shrink-0 text-[12px] font-semibold text-slate-500">
                {it.kind === 'entered' ? `${lang === 'ar' ? 'س' : 'Q'}${it.order + 1}` : '+'}
              </span>
              <div className="min-w-0 flex-1">
                <h4 className="text-[14px] font-semibold leading-snug text-slate-100" dir="auto">{title}</h4>
                <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1">
                  <Status status={status} />
                  {it.kind === 'additional'
                    ? <span className="text-[12px] text-slate-500" title={t('additionalHint')}>{t('additionalQuestion')}</span>
                    : <span className="text-[12px] text-slate-500">{t(tk('type_', it.type))}</span>}
                  {q && q.points_total > 0 && <span className="text-[12px] text-slate-500">{t('colPoints')} <span className="num text-slate-300">{q.points_covered}/{q.points_total}</span></span>}
                  {flags.map((f) => <span key={f} className="chip bg-ink-800 text-slate-400">{t(tk('flag_', f))}</span>)}
                </div>
              </div>
              {q && (
                <button onClick={() => pb.seek(q.q_start)} className="num shrink-0 rounded-md border border-ink-700 px-1.5 py-0.5 text-[12px] font-medium text-slate-300 hover:border-cyan-400 hover:text-cyan-300">
                  {mmss(q.q_start)}
                </button>
              )}
            </header>

            <div className="ms-10 mt-3 space-y-3">
              {q && <MatchInfoLine q={q} />}
              {q && (
                <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5 text-[12px] text-slate-500">
                  <span>{t('boundsQ')} <span className="num text-slate-300">{mmss(q.q_start)}–{mmss(q.q_end)}</span></span>
                  <span>{t('boundsA')} <span className="num text-slate-300">{q.answer_detected === false ? '—' : `${mmss(q.a_start)}–${mmss(q.a_end)}`}</span></span>
                  <button onClick={() => onReview(q)}
                    className={`inline-flex items-center gap-1 font-medium hover:underline ${q.needs_review ? 'text-amber-200' : 'text-cyan-300'}`}>
                    <ScanSearch size={13} />{t('reviewMatch')}</button>
                  {report.job_id !== 'demo' && (
                    <button onClick={onEditBounds} className="inline-flex items-center gap-1 text-cyan-300 hover:underline"><PencilLine size={13} />{t('editBoundaries')}</button>
                  )}
                </div>
              )}
              {!q && <p className="text-[13px] text-slate-400">{t('notDetectedHint')}</p>}
              {q?.match_status === 'no_answer' && <p className="text-[13px] text-violet-200">{t('noAnswerHint')}</p>}

              {q && q.spoken_text && it.kind === 'entered' && q.spoken_text.trim() !== title.trim() && (
                <p className="border-s-2 border-ink-700 ps-2 text-[12px] text-slate-500" dir="auto">“{q.spoken_text}”</p>
              )}

              {q?.content?.summary && (
                <div>
                  <div className={SECTION}>{q.content.summary_source === 'excerpt' ? t('answerOpening') : t('answerSummary')}</div>
                  <p className="mt-1 text-[13.5px] leading-relaxed text-slate-200" dir="auto">{q.content.summary}</p>
                </div>
              )}

              {points.length > 0 && (
                <div>
                  <div className={SECTION}>{t('expectedCoverage')}</div>
                  <ul className="mt-1.5 space-y-1.5">
                    {points.map((p, k) => (
                      <li key={k} className="flex items-start gap-2 text-[13px]">
                        <span className={`mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full text-[10px] font-bold ${POINT_ICON[p.status].cls}`}
                          aria-label={t(tk('pt_', p.status))}>{POINT_ICON[p.status].icon}</span>
                        <div className="min-w-0 flex-1">
                          <span dir="auto" className="text-slate-200">{p.point}</span>
                          <span className="ms-2 text-[12px] text-slate-500">{t(tk('pt_', p.status))}</span>
                          {p.time_s != null && (
                            <button onClick={() => pb.seek(p.time_s!)} className="mt-0.5 block text-start text-[12px] text-slate-400 hover:text-cyan-300">
                              <span className="num me-1.5 font-medium text-cyan-300">{mmss(p.time_s)}</span><span dir="auto">“{p.quote}”</span>
                            </button>
                          )}
                        </div>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {q && q.match_status !== 'no_answer' && (
                <div>
                  <div className={SECTION}>{t('behavior')}</div>
                  {obs && obs.evidence.length > 0 ? (
                    <>
                      <p className="mt-1 text-[13px] text-slate-300">{bi(obs.text)}</p>
                      <table className="mt-2 w-full text-[12px]">
                        <thead className="text-slate-500"><tr className="[&>th]:py-1 [&>th]:text-start [&>th]:font-normal">
                          <th>{t('evidence')}</th><th>{t('value')}</th><th>{t('baseline')}</th></tr></thead>
                        <tbody>
                          {obs.evidence.map((e) => (
                            <tr key={e.metric} className="border-t border-ink-700">
                              <td className="py-1 text-slate-300">{bi(report.metric_specs[e.metric]?.name) || e.metric}</td>
                              <td className="num py-1 font-medium text-slate-100">{fmtMetric(e.metric, e.value)} <span className="text-slate-500">{e.direction === 'higher' ? '↑' : '↓'}</span></td>
                              <td className="num py-1 text-slate-500">{fmtMetric(e.metric, e.baseline)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                      <button onClick={() => pb.seek(obs.timestamp_s)} className="mt-1.5 inline-flex items-center gap-1 text-[12px] text-cyan-300 hover:underline">
                        <CirclePlay size={13} />{t('jump')} <span className="num">{obs.timestamp}</span></button>
                    </>
                  ) : <p className="mt-1 text-[13px] text-slate-500">{t('noBehaviorChange')}</p>}
                </div>
              )}

              <label className="block">
                <span className={SECTION}>{t('yourNote')}</span>
                <textarea rows={2} dir="auto" value={notes.per_question[key] ?? ''} onChange={(e) => setNote(key, e.target.value)}
                  className="mt-1 w-full rounded-md border border-ink-700 bg-ink-900 px-2.5 py-1.5 text-[13px] outline-none focus:border-cyan-400" />
              </label>

              {q && q.answer_detected !== false && (
                <button onClick={() => pb.seek(q.a_start)} className="btn-ghost !h-7 text-[12px]"><CirclePlay size={14} />{t('jumpToAnswer')}</button>
              )}
            </div>
          </article>
        )
      })}
    </div>
  )
}
