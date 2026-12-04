import { useMemo, useState, type ReactNode } from 'react'
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { fmtMetric, num, questionLabels, shortTitle } from '../format'
import { useI18n } from '../i18n'
import type { Report } from '../types'
import type { Playback } from '../usePlayback'

/** Indicators offered in the main chart, in this order. */
const METRICS = ['speech_rate_wpm', 'silence_before_s', 'pauses_per_min', 'fillers_per_100_words', 'loudness_mean_db', 'head_movement']
const MIN_POINTS = 3 // fewer answers with a value than this: no chart, no trend
const AXIS = { stroke: '#64748b', fontSize: 11 }
const TOOLTIP_STYLE = { background: '#0a1730', border: '1px solid #284a80', borderRadius: 8, color: '#e2e8f0', fontSize: 12 }
const UNITS: Record<string, { en: string; ar: string }> = {
  wpm: { en: 'words/min', ar: 'كلمة/دقيقة' }, s: { en: 's', ar: 'ث' }, '/min': { en: 'per min', ar: 'في الدقيقة' },
  '/100w': { en: 'per 100 words', ar: 'لكل 100 كلمة' }, dB: { en: 'dB', ar: 'ديسيبل' }, '%': { en: '% of frame', ar: '٪ من الإطار' },
}

function Empty({ children }: { children: ReactNode }) {
  return <div className="flex h-40 items-center justify-center rounded-xl border border-dashed border-ink-600 px-4 text-center text-sm text-slate-400">{children}</div>
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <details className="group rounded-xl border border-ink-700 bg-ink-850/40">
      <summary className="cursor-pointer select-none px-4 py-2.5 text-sm font-medium text-slate-200">
        <span className="me-2 inline-block transition group-open:rotate-90">›</span>{title}
      </summary>
      <div className="px-4 pb-4">{children}</div>
    </details>
  )
}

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

/** Changes tab: one main chart with an indicator selector; secondary details are collapsible. */
export function ChangesTab({ report, pb }: { report: Report; pb: Playback }) {
  const { t, bi, lang } = useI18n()
  const labels = useMemo(() => questionLabels(report, lang), [report, lang])
  const counts = Object.fromEntries(METRICS.map((m) => [m, report.questions.filter((q) => num(q.metrics[m]) !== null).length]))
  const [metric, setMetric] = useState(METRICS.find((m) => counts[m] >= MIN_POINTS) ?? METRICS[0])
  const unit = report.metric_specs[metric]?.unit ?? ''
  const unitTxt = UNITS[unit]?.[lang] ?? unit
  const name = bi(report.metric_specs[metric]?.name) || metric
  const base = num(report.baseline?.[metric])
  const data = report.questions.map((q) => {
    const l = labels.get(q.index)
    return { short: l?.short ?? '', title: l?.title ?? '', value: num(q.metrics[metric]), flagged: Boolean(q.flags?.[metric]), start: q.q_start }
  })
  const missing = data.filter((d) => d.value === null).length

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-1.5" role="tablist" aria-label={t('changesMetric')}>
        {METRICS.map((m) => {
          const off = counts[m] === 0
          return (
            <button key={m} onClick={() => setMetric(m)} disabled={off} title={off ? t('metricUnavailable') : undefined}
              className={`rounded-lg px-2.5 py-1 text-xs transition ${m === metric ? 'bg-cyan-500 text-ink-950' : off ? 'cursor-not-allowed bg-ink-800/50 text-slate-600 line-through' : 'bg-ink-800 text-slate-300 hover:text-cyan-200'}`}>
              {bi(report.metric_specs[m]?.name) || m}
            </button>
          )
        })}
      </div>

      <div>
        <h3 className="text-sm font-semibold text-slate-100">{name} <span className="font-normal text-slate-400">({unitTxt})</span></h3>
        <p className="mt-1 text-xs text-slate-400">{t('indicatorNote')}</p>
      </div>

      {counts[metric] === 0 ? <Empty>{t('metricUnavailable')}</Empty>
        : counts[metric] < MIN_POINTS ? <Empty>{t('insufficientData')}</Empty> : (
          <>
            <div className="h-64" dir="ltr">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data} margin={{ top: 16, right: 16, bottom: 18, left: -6 }}>
                  <CartesianGrid stroke="#1a335f" strokeDasharray="3 3" />
                  <XAxis dataKey="short" {...AXIS} interval={0} height={38}
                    tick={(p: any) => {
                      const d = data[p.index]
                      return (
                        <g transform={`translate(${p.x},${p.y + 10})`}>
                          <text textAnchor="middle" fill="#cbd5e1" fontSize={11} fontWeight={700}>{d?.short}</text>
                          <text y={13} textAnchor="middle" fill="#64748b" fontSize={9}>{shortTitle(d?.title ?? '', 14)}</text>
                        </g>
                      )
                    }} />
                  <YAxis {...AXIS} />
                  <Tooltip contentStyle={TOOLTIP_STYLE}
                    labelFormatter={(_, p: any) => { const d = p?.[0]?.payload; return d ? `${d.short} — ${shortTitle(d.title, 60)}` : '' }}
                    formatter={(v) => [v == null ? t('noValue') : `${fmtMetric(metric, v)} ${unitTxt}`, name]} />
                  {base !== null && <ReferenceLine y={base} stroke="#94a3b8" strokeDasharray="5 4"
                    label={{ value: `${t('candidateMedian')}: ${fmtMetric(metric, base)}`, fill: '#94a3b8', fontSize: 10, position: 'insideTopRight' }} />}
                  <Line type="linear" dataKey="value" stroke="#22d3ee" strokeWidth={2} isAnimationActive={false} connectNulls={false}
                    dot={(p: any) => p.payload.value == null ? <g key={p.index} /> : (
                      <circle key={p.index} cx={p.cx} cy={p.cy} r={p.payload.flagged ? 7 : 5}
                        fill={p.payload.flagged ? '#fbbf24' : '#22d3ee'} stroke="#050d1f" strokeWidth={2}
                        style={{ cursor: 'pointer' }} onClick={() => pb.seek(p.payload.start)} />
                    )} />
                </LineChart>
              </ResponsiveContainer>
            </div>
            <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-400">
              <span className="flex items-center gap-1.5"><span className="h-0 w-5 border-t-2 border-dashed border-slate-400" />{t('candidateMedian')}</span>
              <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-amber-400" />{t('flaggedLegend')}</span>
              {missing > 0 && <span>{missing} {t('valuesMissing')}</span>}
            </div>
          </>
        )}

      <Section title={t('detailsSummary')}><TrendStatements report={report} /></Section>
      <Section title={t('startVsEnd')}><StartVsEnd report={report} metric={metric} unitTxt={unitTxt} labels={labels} /></Section>
      <Section title={t('byType')}><TypeBreakdown report={report} /></Section>
    </div>
  )
}

/** Start vs end for the selected indicator: two compact cards with the real number of questions in each group. */
export function StartVsEnd({ report, metric, unitTxt, labels }: {
  report: Report; metric: string; unitTxt: string; labels: Map<number, { short: string }>
}) {
  const { t } = useI18n()
  const sve = report.trends.start_vs_end
  const group = (idx: number[]) => {
    const qs = report.questions.filter((q) => idx.includes(q.index))
    const vals = qs.map((q) => num(q.metrics[metric])).filter((v): v is number => v !== null)
    return { names: qs.map((q) => labels.get(q.index)?.short ?? ''), n: vals.length, mean: vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : null }
  }
  if (!sve) return <Empty>{t('insufficientData')}</Empty>
  const a = group(sve.first_indices)
  const b = group(sve.last_indices)
  return (
    <div className="space-y-2">
      <p className="text-xs text-slate-400">{t('startEndNote')}</p>
      {a.n < 2 || b.n < 2 ? <Empty>{t('insufficientDataGroups')}</Empty> : (
        <div className="grid grid-cols-2 gap-3">
          {[[t('startGroup'), a], [t('endGroup'), b]].map(([label, g]: any) => (
            <div key={label} className="rounded-xl border border-ink-700 bg-ink-800/60 p-3">
              <div className="text-xs text-slate-400">{label} · <span className="num">{g.n}</span> {t('questionsCount')} ({g.names.join('، ')})</div>
              <div className="num mt-1 text-2xl font-bold text-slate-100">{fmtMetric(metric, g.mean)} <span className="text-xs font-normal text-slate-400">{unitTxt}</span></div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export function TypeBreakdown({ report }: { report: Report }) {
  const { t, bi } = useI18n()
  const types = Object.keys(report.trends.by_type || {})
  if (types.length < 2) return <p className="text-sm text-slate-400">{t('insufficientData')}</p>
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
      <p className="px-3 py-2 text-[11px] text-slate-500">{t('typeNote')}</p>
    </div>
  )
}
