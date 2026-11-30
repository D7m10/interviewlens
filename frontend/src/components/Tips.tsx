import { fmtMetric } from '../format'
import { useI18n } from '../i18n'
import type { Report } from '../types'
import type { Playback } from '../usePlayback'

export default function Tips({ report, pb }: { report: Report; pb: Playback }) {
  const { t, bi } = useI18n()
  if (!report.tips.length) return <p className="text-sm text-slate-400">{t('noTips')}</p>
  return (
    <ol className="space-y-3">
      {report.tips.map((tip, i) => (
        <li key={tip.id} className="rounded-xl border border-ink-700 bg-ink-800/50 p-4">
          <div className="flex gap-3">
            <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-cyan-500/20 text-xs font-bold text-cyan-300">{i + 1}</span>
            <p className="text-sm leading-relaxed text-slate-200">{bi(tip.text)}</p>
          </div>
          <div className="mt-2 flex flex-wrap gap-1.5 ps-9">
            <span className="text-xs text-slate-500">{t('evidence')}:</span>
            {tip.evidence.map((ev, k) =>
              ev.timestamp_s != null ? (
                <button key={k} onClick={() => pb.seek(ev.timestamp_s!)}
                  className="num chip bg-cyan-500/10 text-cyan-300 hover:bg-cyan-500/25"
                  title={bi(report.metric_specs[ev.metric]?.name)}>
                  {ev.timestamp}{ev.value != null ? ` · ${fmtMetric(ev.metric, ev.value)}` : ''}
                </button>
              ) : (
                <span key={k} className="num chip bg-ink-700 text-slate-300">
                  {bi(report.metric_specs[ev.metric]?.name)}: {fmtMetric(ev.metric, ev.baseline)} → {fmtMetric(ev.metric, ev.value)}
                </span>
              ),
            )}
          </div>
        </li>
      ))}
    </ol>
  )
}
