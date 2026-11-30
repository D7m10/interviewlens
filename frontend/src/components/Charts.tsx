import { useState } from 'react'
import { Bar, BarChart, CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { fmtMetric, num } from '../format'
import { useI18n } from '../i18n'
import type { Report } from '../types'
import type { Playback } from '../usePlayback'

const TREND_CHOICES = ['speech_rate_wpm', 'silence_before_s', 'fillers_per_100_words', 'pauses_per_min', 'head_movement', 'gaze_away_ratio']
const AXIS = { stroke: '#64748b', fontSize: 11 }
const TOOLTIP_STYLE = { background: '#0a1730', border: '1px solid #284a80', borderRadius: 8, color: '#e2e8f0', fontSize: 12 }

export function TrendStatements({ report }: { report: Report }) {
  const { bi } = useI18n()
  return (
    <ul className="space-y-2">
      {report.trends.statements.map((s, i) => (
        <li key={i} className="flex gap-2 rounded-lg bg-ink-800/70 px-3 py-2 text-sm text-slate-200">
          <span className="text-cyan-400">{s.kind === 'none' ? '•' : s.kind === 'progression' ? '↗' : s.kind === 'question_type' ? '⇄' : '◐'}</span>
          {bi(s.text)}
        </li>
      ))}
    </ul>
  )
}

export function PerQuestionTrend({ report, pb }: { report: Report; pb: Playback }) {
  const { t, bi } = useI18n()
  const available = TREND_CHOICES.filter((m) => report.questions.some((q) => num(q.metrics[m]) !== null))
  const [metric, setMetric] = useState(available[0] ?? 'speech_rate_wpm')
  const data = report.questions.map((q, i) => ({
    name: `Q${i + 1}`, value: num(q.metrics[metric]), flagged: Boolean(q.flags?.[metric]), start: q.q_start,
  }))
  const base = num(report.baseline?.[metric])
  return (
    <div>
      <div className="mb-3 flex flex-wrap gap-1.5">
        {available.map((m) => (
          <button key={m} onClick={() => setMetric(m)}
            className={`rounded-lg px-2.5 py-1 text-xs transition ${m === metric ? 'bg-cyan-500 text-ink-950' : 'bg-ink-800 text-slate-300 hover:text-cyan-200'}`}>
            {bi(report.metric_specs[m]?.name) || m}
          </button>
        ))}
      </div>
      <div className="h-56" dir="ltr">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 10, right: 16, bottom: 0, left: -10 }}>
            <CartesianGrid stroke="#1a335f" strokeDasharray="3 3" />
            <XAxis dataKey="name" {...AXIS} />
            <YAxis {...AXIS} />
            <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(v) => fmtMetric(metric, v)} />
            {base !== null && <ReferenceLine y={base} stroke="#94a3b8" strokeDasharray="5 4"
              label={{ value: t('baseline'), fill: '#94a3b8', fontSize: 10, position: 'insideTopRight' }} />}
            <Line type="monotone" dataKey="value" stroke="#22d3ee" strokeWidth={2.5} isAnimationActive={false}
              dot={(p: any) => (
                <circle key={p.index} cx={p.cx} cy={p.cy} r={p.payload.flagged ? 7 : 5}
                  fill={p.payload.flagged ? '#fbbf24' : '#22d3ee'} stroke="#050d1f" strokeWidth={2}
                  style={{ cursor: 'pointer' }} onClick={() => pb.seek(p.payload.start)} />
              )} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

export function StartVsEnd({ report }: { report: Report }) {
  const { t, bi } = useI18n()
  const sve = report.trends.start_vs_end
  if (!sve) return <p className="text-sm text-slate-400">—</p>
  const rows = sve.metrics
  return (
    <div>
      <div className="mb-2 flex gap-4 text-xs text-slate-400">
        <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-sm bg-sky-400" />{t('firstThird')} (Q{sve.first_indices.map((i) => i + 1).join(', Q')})</span>
        <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-sm bg-cyan-300" />{t('lastThird')} (Q{sve.last_indices.map((i) => i + 1).join(', Q')})</span>
      </div>
      <div className="grid grid-cols-2 gap-3 xl:grid-cols-3">
        {rows.map((r) => (
          <div key={r.metric} className={`rounded-xl border p-2 ${r.changed ? 'border-amber-400/60' : 'border-ink-700'}`}>
            <div className="mb-1 line-clamp-1 text-xs text-slate-300">{bi(report.metric_specs[r.metric]?.name) || r.metric}</div>
            <div className="h-24" dir="ltr">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={[{ n: t('firstThird'), v: r.first }, { n: t('lastThird'), v: r.last }]} margin={{ top: 14, right: 4, left: 4, bottom: 0 }}>
                  <XAxis dataKey="n" hide />
                  <YAxis hide domain={[0, 'auto']} />
                  <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(v) => fmtMetric(r.metric, v)} cursor={{ fill: '#ffffff10' }} />
                  <Bar dataKey="v" radius={[4, 4, 0, 0]} isAnimationActive={false}
                    label={{ position: 'top', fill: '#cbd5e1', fontSize: 10, formatter: (v: unknown) => fmtMetric(r.metric, v) }}
                    shape={(p: any) => <rect x={p.x} y={p.y} width={p.width} height={p.height} rx={4} fill={p.index === 0 ? '#38bdf8' : '#67e8f9'} />} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export function TypeBreakdown({ report }: { report: Report }) {
  const { t, bi } = useI18n()
  const types = Object.keys(report.trends.by_type || {})
  if (types.length < 2) return null
  const metrics = ['speech_rate_wpm', 'silence_before_s', 'fillers_per_100_words']
  return (
    <div className="overflow-x-auto rounded-xl border border-ink-700">
      <table className="w-full text-xs">
        <thead className="bg-ink-800 text-slate-400">
          <tr><th className="px-3 py-1.5 text-start">{t('colType')}</th>
            {metrics.map((m) => <th key={m} className="px-3 py-1.5 text-start">{bi(report.metric_specs[m]?.name)}</th>)}</tr>
        </thead>
        <tbody>
          {types.map((ty) => (
            <tr key={ty} className="border-t border-ink-700/70">
              <td className="px-3 py-1.5">{t(`type_${ty}` as any)} <span className="text-slate-500">×{report.trends.by_type[ty].count}</span></td>
              {metrics.map((m) => <td key={m} className="num px-3 py-1.5">{fmtMetric(m, report.trends.by_type[ty][m])}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
