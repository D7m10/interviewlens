import { mmss } from '../api'
import { Q_COLORS } from '../format'
import { useI18n } from '../i18n'
import type { Report } from '../types'
import type { Playback } from '../usePlayback'

/** Full-duration timeline: question blocks, observation markers and playhead. Always LTR like the video bar. */
export default function Timeline({ report, pb }: { report: Report; pb: Playback }) {
  const { t, bi } = useI18n()
  const dur = Math.max(pb.duration || report.duration_s, 1)
  const pct = (x: number) => `${Math.min(100, Math.max(0, (x / dur) * 100))}%`

  const onBarClick = (e: React.MouseEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect()
    pb.seek(((e.clientX - rect.left) / rect.width) * dur)
  }

  return (
    <div className="panel p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="panel-title">{t('timeline')}</h3>
        <span className="num text-xs text-slate-400">{mmss(pb.time)} / {mmss(dur)}</span>
      </div>
      <div dir="ltr">
        <div className="relative h-14 cursor-pointer rounded-lg bg-ink-800" onClick={onBarClick}>
          {report.questions.map((q, i) => {
            const color = Q_COLORS[i % Q_COLORS.length]
            return (
              <div key={q.index} className="absolute top-2 bottom-2 flex overflow-hidden rounded-md ring-1 ring-black/30"
                style={{ left: pct(q.q_start), width: `calc(${pct(q.a_end - q.q_start)})` }}
                title={`Q${i + 1} · ${q.question_title || q.question_text}`}
                onClick={(e) => { e.stopPropagation(); pb.seek(q.q_start) }}>
                <div style={{ width: `${((q.q_end - q.q_start) / Math.max(0.01, q.a_end - q.q_start)) * 100}%`, background: color }}
                  className="h-full opacity-95" />
                <div className="h-full flex-1" style={{ background: color, opacity: 0.38 }} />
                <span className="pointer-events-none absolute left-1 top-0.5 text-[10px] font-bold text-ink-950">Q{i + 1}</span>
              </div>
            )
          })}
          {report.observations.map((o) => (
            <button key={o.id} title={`${o.timestamp} · ${bi(o.text).slice(0, 120)}`}
              onClick={(e) => { e.stopPropagation(); pb.seek(o.timestamp_s) }}
              className={`absolute -bottom-1.5 z-10 h-3.5 w-3.5 -translate-x-1/2 rounded-full border-2 border-ink-950 shadow ${
                o.severity === 'high' ? 'bg-amber-400' : o.severity === 'medium' ? 'bg-amber-200' : 'bg-slate-300'}`}
              style={{ left: pct(o.timestamp_s) }} aria-label={`${t('observation')} ${o.timestamp}`} />
          ))}
          <div className="pointer-events-none absolute top-0 bottom-0 z-20 w-0.5 bg-white shadow-[0_0_8px_white]" style={{ left: pct(pb.time) }} />
        </div>
        <div className="mt-2 flex justify-between text-[10px] text-slate-500 num">
          {[0, 0.25, 0.5, 0.75, 1].map((f) => <span key={f}>{mmss(f * dur)}</span>)}
        </div>
      </div>
      <div className="mt-2 flex flex-wrap gap-4 text-xs text-slate-400">
        <span className="flex items-center gap-1.5"><span className="h-2.5 w-4 rounded-sm bg-cyan-400" />{t('question')}</span>
        <span className="flex items-center gap-1.5"><span className="h-2.5 w-4 rounded-sm bg-cyan-400/40" />{t('answer')}</span>
        <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-amber-400" />{t('observation')}</span>
      </div>
    </div>
  )
}
