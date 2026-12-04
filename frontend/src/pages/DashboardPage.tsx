import { useEffect, useState } from 'react'
import { getPositions } from '../api'
import { tk, useI18n } from '../i18n'
import { navigate } from '../nav'
import type { Position, PositionInterview } from '../types'

function stageLabel(iv: PositionInterview): string {
  if (iv.stage === 'awaiting_upload' || iv.stage === 'done' || iv.stage === 'error') return iv.stage
  return 'processing'
}

export default function DashboardPage() {
  const { t, lang } = useI18n()
  const [positions, setPositions] = useState<Position[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [picked, setPicked] = useState<Record<string, string[]>>({})

  useEffect(() => { getPositions().then(setPositions).catch((e) => setError(e.message)) }, [])

  const toggle = (job: string, id: string) => setPicked((p) => {
    const cur = p[job] ?? []
    const next = cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id].slice(-2)
    return { ...p, [job]: next }
  })
  const fmtDate = (ts: number) => new Date(ts * 1000).toLocaleDateString(lang === 'ar' ? 'ar' : 'en', { dateStyle: 'medium' })

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <section className="flex flex-wrap items-end justify-between gap-4">
        <div className="max-w-2xl">
          <span className="chip bg-cyan-500/15 text-cyan-300">Adaptech · HR</span>
          <h1 className="mt-3 text-3xl font-bold">{t('dashTitle')}</h1>
          <p className="mt-2 text-slate-300">{t('dashText')}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button className="btn-ghost" onClick={() => navigate('#/demo')}>▶ {t('openDemo')}</button>
          <button className="btn-primary" onClick={() => navigate('#/new')}>＋ {t('newInterview')}</button>
        </div>
      </section>

      {error && <p className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-200">{error}</p>}
      {positions === null && !error && <p className="text-slate-400">{t('loading')}</p>}
      {positions?.length === 0 && (
        <div className="panel p-10 text-center text-slate-400">{t('noInterviews')}</div>
      )}

      {positions?.map((p) => {
        const sel = picked[p.job_title] ?? []
        const doneCount = p.interviews.filter((i) => i.stage === 'done').length
        return (
          <section key={p.job_title} className="panel p-4">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-semibold text-cyan-200">{p.job_title}</h2>
              {doneCount >= 2 && (
                <div className="flex items-center gap-2 text-xs text-slate-400">
                  <span>{t('compareHint')}</span>
                  <button className="btn-ghost !px-3 !py-1.5" disabled={sel.length !== 2}
                    onClick={() => navigate(`#/compare/${sel[0]}/${sel[1]}`)}>⇄ {t('compare')}</button>
                </div>
              )}
            </div>
            <div className="overflow-x-auto rounded-xl border border-ink-700">
              <table className="w-full text-sm">
                <thead className="bg-ink-800 text-xs text-slate-300">
                  <tr className="[&>th]:px-3 [&>th]:py-2 [&>th]:text-start [&>th]:font-medium">
                    {doneCount >= 2 && <th />}
                    <th>{t('candidate')}</th><th>{t('date')}</th><th>{t('questions')}</th><th>{t('status')}</th>
                    <th>{t('finalDecision')}</th><th />
                  </tr>
                </thead>
                <tbody>
                  {p.interviews.map((iv) => {
                    const st = stageLabel(iv)
                    return (
                      <tr key={iv.id} className="border-t border-ink-700/70">
                        {doneCount >= 2 && (
                          <td className="px-3 py-2">
                            <input type="checkbox" disabled={iv.stage !== 'done'} checked={sel.includes(iv.id)}
                              onChange={() => toggle(p.job_title, iv.id)} className="accent-cyan-500" aria-label={t('compare')} />
                          </td>
                        )}
                        <td className="px-3 py-2 font-medium" dir="auto">{iv.candidate_label}</td>
                        <td className="px-3 py-2 text-slate-400"><bdi>{fmtDate(iv.created_at)}</bdi></td>
                        <td className="num px-3 py-2 text-slate-400">{iv.question_count}</td>
                        <td className="px-3 py-2">
                          <span className={`chip ${st === 'done' ? 'bg-cyan-500/15 text-cyan-200' : st === 'error' ? 'bg-rose-500/15 text-rose-200' : 'bg-ink-700 text-slate-300'}`}
                            title={iv.error ?? ''}>{t(tk('st_', st))}</span>
                        </td>
                        <td className="px-3 py-2 text-slate-300">{iv.decision ? t(tk('dec_', iv.decision)) : <span className="text-slate-500">{t('dec_none')}</span>}</td>
                        <td className="px-3 py-2 text-end">
                          {iv.stage === 'done'
                            ? <button className="btn-ghost !px-3 !py-1" onClick={() => navigate(`#/report/${iv.id}`)}>{t('open')}</button>
                            : <button className="btn-ghost !px-3 !py-1" onClick={() => navigate(`#/upload/${iv.id}`)}>{iv.stage === 'awaiting_upload' || iv.stage === 'error' ? t('upload') : t('open')}</button>}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </section>
        )
      })}
    </div>
  )
}
