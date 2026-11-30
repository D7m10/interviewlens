import { mmss } from '../api'
import { MATCH_COLOR } from '../format'
import { tk, useI18n } from '../i18n'
import type { Report } from '../types'
import type { Playback } from '../usePlayback'

/** Full-duration timeline: question blocks colored by match status, observation markers, playhead. Always LTR. */
export default function Timeline({ report, pb }: { report: Report; pb: Playback }) {
  const { t, bi } = useI18n()
  const dur = Math.max(pb.duration || report.duration_s, 1)
  const pct = (x: number) => `${Math.min(100, Math.max(0, (x / dur) * 100))}%`
  const label = (i: number) => report.questions[i]?.source === 'additional' ? '+' : `Q${(enteredOrder.get(i) ?? i) + 1}`
  const enteredOrder = new Map<number, number>()
  report.entered_questions.forEach((e) => { if (e.segment_index != null) enteredOrder.set(e.segment_index, e.order) })

  const onBarClick = (e: React.MouseEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect()
    pb.seek(((e.clientX - rect.left) / rect.width) * dur)
  }
  const notDetected = report.entered_questions.filter((e) => e.status === 'not_detected')

  return (
    <div className="panel p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="panel-title">{t('timeline')}</h3>
        <span className="num text-xs text-slate-400">{mmss(pb.time)} / {mmss(dur)}</span>
      </div>
      <div dir="ltr">
        <div className="relative h-14 cursor-pointer rounded-lg bg-ink-800" onClick={onBarClick} data-testid="timeline-bar">
          {report.questions.map((q, i) => {
            const key = q.source === 'additional' ? 'additional' : q.match_status
            const color = MATCH_COLOR[key] ?? MATCH_COLOR.answered
            return (
              <div key={q.index} className="absolute top-2 bottom-2 flex overflow-hidden rounded-md ring-1 ring-black/30"
                style={{ left: pct(q.q_start), width: pct(q.a_end - q.q_start) }}
                title={`${label(i)} · ${q.question_title || q.question_text} · ${q.source === 'additional' ? t('additionalQuestion') : t(tk('match_', q.match_status))}`}
                onClick={(e) => { e.stopPropagation(); pb.seek(q.q_start) }}>
                <div style={{ width: `${((q.q_end - q.q_start) / Math.max(0.01, q.a_end - q.q_start)) * 100}%`, background: color }}
                  className="h-full opacity-95" />
                <div className="h-full flex-1" style={{ background: color, opacity: 0.38 }} />
                <span className="pointer-events-none absolute left-1 top-0.5 text-[10px] font-bold text-ink-950">{label(i)}</span>
              </div>
            )
          })}
          {report.observations.map((o) => (
            <button key={o.id} title={`${o.timestamp} · ${bi(o.text).slice(0, 120)}`}
              onClick={(e) => { e.stopPropagation(); pb.seek(o.timestamp_s) }}
              className={`absolute -bottom-1.5 z-10 h-3.5 w-3.5 -translate-x-1/2 rounded-full border-2 border-ink-950 shadow ${
                o.severity === 'high' ? 'bg-white' : o.severity === 'medium' ? 'bg-slate-200' : 'bg-slate-400'}`}
              style={{ left: pct(o.timestamp_s) }} aria-label={`${t('observation')} ${o.timestamp}`} />
          ))}
          <div className="pointer-events-none absolute top-0 bottom-0 z-20 w-0.5 bg-white shadow-[0_0_8px_white]" style={{ left: pct(pb.time) }} />
        </div>
        <div className="mt-2 flex justify-between text-[10px] text-slate-500 num">
          {[0, 0.25, 0.5, 0.75, 1].map((f) => <span key={f}>{mmss(f * dur)}</span>)}
        </div>
      </div>
      <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-400">
        {(['answered', 'partial', 'not_answered'] as const).map((k) => (
          <span key={k} className="flex items-center gap-1.5"><span className="h-2.5 w-4 rounded-sm" style={{ background: MATCH_COLOR[k] }} />{t(tk('match_', k))}</span>
        ))}
        <span className="flex items-center gap-1.5"><span className="h-2.5 w-4 rounded-sm" style={{ background: MATCH_COLOR.additional }} />{t('additionalQuestion')}</span>
        <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-white" />{t('observation')}</span>
      </div>
      {notDetected.length > 0 && (
        <div className="mt-2 text-xs text-slate-400">
          <span className="chip me-1 bg-slate-500/20 text-slate-300">{t('match_not_detected')}</span>
          {notDetected.map((e) => <span key={e.id} className="me-2" dir="auto">Q{e.order + 1}</span>)}
        </div>
      )}
    </div>
  )
}
