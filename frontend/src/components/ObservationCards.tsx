import { fmtMetric } from '../format'
import { tk, useI18n } from '../i18n'
import type { Report } from '../types'
import type { Playback } from '../usePlayback'

const SEV_CLASS = {
  high: 'border-amber-400 bg-amber-400/5',
  medium: 'border-amber-200/70 bg-amber-200/5',
  low: 'border-slate-400/60 bg-slate-400/5',
}

export default function ObservationCards({ report, pb }: { report: Report; pb: Playback }) {
  const { t, bi } = useI18n()
  if (!report.observations.length) return <p className="text-sm text-slate-400">{t('noObservations')}</p>
  return (
    <div className="space-y-3">
      <p className="text-xs text-slate-400">{t('observationsHint')}</p>
      {report.observations.map((o) => {
        const q = report.questions.find((x) => x.index === o.question_index)
        const active = q && pb.time >= q.q_start && pb.time <= q.a_end
        return (
          <article key={o.id}
            className={`rounded-xl border-s-4 p-4 transition ${SEV_CLASS[o.severity]} ${active ? 'ring-1 ring-cyan-400/60' : ''}`}>
            <header className="flex flex-wrap items-center gap-2">
              <button onClick={() => pb.seek(o.timestamp_s)} className="num rounded-md bg-cyan-500/15 px-2 py-0.5 text-sm font-bold text-cyan-300 hover:bg-cyan-500/30">
                {o.timestamp}
              </button>
              <h4 className="flex-1 font-semibold">
                <span className="text-slate-400">Q{o.question_index + 1} · </span><bdi>{o.question_title}</bdi>
              </h4>
              <span className="chip bg-ink-700 text-slate-300">{t(tk('sev_', o.severity))}</span>
            </header>
            <p className="mt-2 leading-relaxed text-slate-200">{bi(o.text)}</p>
            {o.evidence.length > 0 && (
              <div className="mt-3 overflow-hidden rounded-lg border border-ink-700 text-xs">
                <div className="grid grid-cols-[1.6fr_1fr_1fr] bg-ink-800 px-3 py-1.5 text-slate-400">
                  <span>{t('evidence')}</span><span>{t('value')}</span><span>{t('baseline')}</span>
                </div>
                {o.evidence.map((e) => (
                  <div key={e.metric} className="grid grid-cols-[1.6fr_1fr_1fr] border-t border-ink-700/70 px-3 py-1.5">
                    <span className="text-slate-300">{bi(report.metric_specs[e.metric]?.name) || e.metric}</span>
                    <span className="num font-semibold text-amber-200">{fmtMetric(e.metric, e.value)} {e.direction === 'higher' ? '↑' : '↓'}</span>
                    <span className="num text-slate-400">{fmtMetric(e.metric, e.baseline)}</span>
                  </div>
                ))}
              </div>
            )}
            {o.content_flags.length > 0 && (
              <div className="mt-3 flex flex-wrap gap-1.5">
                {o.content_flags.map((f) => <span key={f} className="chip bg-ink-700 text-slate-200">{t(tk('flag_', f))}</span>)}
              </div>
            )}
            {q?.content?.evidence_quote && (
              <blockquote dir="auto" className="mt-3 border-s-2 border-ink-600 ps-3 text-xs italic text-slate-400">
                {t('quote')}: “{q.content.evidence_quote}”
              </blockquote>
            )}
            <button onClick={() => pb.seek(o.timestamp_s)} className="btn-ghost mt-3 !px-3 !py-1.5 text-xs">⏵ {t('jump')}</button>
          </article>
        )
      })}
    </div>
  )
}
