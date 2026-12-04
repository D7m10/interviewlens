import { Columns2, Plus, Trash2 } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { deleteJob, getPositions } from '../api'
import { ConfirmDialog, toast } from '../components/Dialogs'
import { tk, useI18n } from '../i18n'
import { navigate } from '../nav'
import type { Position, PositionInterview } from '../types'

const STAGE_DOT: Record<string, string> = { done: '#2f855a', error: '#c53030', awaiting_upload: '#a1a1aa', processing: '#c98a1a' }

function stageLabel(iv: PositionInterview): string {
  if (iv.stage === 'awaiting_upload' || iv.stage === 'done' || iv.stage === 'error') return iv.stage
  return 'processing'
}

export default function DashboardPage() {
  const { t, lang } = useI18n()
  const [positions, setPositions] = useState<Position[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [picked, setPicked] = useState<Record<string, string[]>>({})

  const [target, setTarget] = useState<PositionInterview | null>(null)
  const [busy, setBusy] = useState(false)
  const [delError, setDelError] = useState<string | null>(null)
  const load = useCallback(() => { getPositions().then(setPositions).catch((e) => setError(e.message)) }, [])
  useEffect(load, [load])

  async function confirmDelete() {
    if (!target) return
    setBusy(true); setDelError(null)
    try {
      await deleteJob(target.id)
      setPositions((ps) => (ps ?? []).map((p) => ({ ...p, interviews: p.interviews.filter((i) => i.id !== target.id) }))
        .filter((p) => p.interviews.length > 0))
      setTarget(null)
      toast(t('deleted'))
    } catch (e) {
      setDelError((e as Error).message)
    } finally { setBusy(false) }
  }

  const toggle = (job: string, id: string) => setPicked((p) => {
    const cur = p[job] ?? []
    const next = cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id].slice(-2)
    return { ...p, [job]: next }
  })
  const fmtDate = (ts: number) => new Date(ts * 1000).toLocaleDateString(lang === 'ar' ? 'ar' : 'en', { dateStyle: 'medium' })

  return (
    <div className="mx-auto max-w-5xl space-y-5">
      <section className="flex flex-wrap items-end justify-between gap-4">
        <div className="max-w-2xl">
          <h1 className="text-[22px] font-semibold tracking-tight">{t('dashTitle')}</h1>
          <p className="mt-1 text-[13px] text-slate-400">{t('dashText')}</p>
        </div>
        <button className="btn-primary" onClick={() => navigate('#/new')}><Plus size={15} />{t('newInterview')}</button>
      </section>

      {error && <p className="rounded-md border border-rose-500/30 bg-rose-500/5 p-3 text-[13px] text-rose-200">{error}</p>}
      {positions === null && !error && <p className="text-slate-400">{t('loading')}</p>}
      {positions?.length === 0 && (
        <div className="panel px-6 py-12 text-center">
          <p className="text-slate-400">{t('noInterviews')}</p>
          <div className="mt-4 flex justify-center gap-2">
            <button className="btn-primary" onClick={() => navigate('#/new')}><Plus size={15} />{t('newInterview')}</button>
            <button className="btn-ghost" onClick={() => navigate('#/demo')}>{t('openDemo')}</button>
          </div>
        </div>
      )}

      {positions && positions.length > 0 && (
        <div className="panel overflow-x-auto">
          <table className="w-full text-[13px]">
            <thead className="border-b border-ink-700 text-[12px] text-slate-400">
              <tr className="[&>th]:px-4 [&>th]:py-2 [&>th]:text-start [&>th]:font-medium">
                <th className="w-8" /><th>{t('candidate')}</th><th>{t('date')}</th><th>{t('questions')}</th><th>{t('status')}</th>
                <th>{t('finalDecision')}</th><th />
              </tr>
            </thead>
            {positions.map((p) => {
              const sel = picked[p.job_title] ?? []
              const doneCount = p.interviews.filter((i) => i.stage === 'done').length
              return (
                <tbody key={p.job_title}>
                  <tr className="border-b border-ink-700 bg-ink-800/60">
                    <td colSpan={7} className="px-4 py-2">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold text-slate-100" dir="auto">{p.job_title}
                          <span className="ms-2 font-normal text-slate-500 num">{p.interviews.length}</span></span>
                        {doneCount >= 2 && (
                          <span className="flex items-center gap-2 text-[12px] text-slate-400">
                            {t('compareHint')}
                            <button className="btn-ghost !h-7" disabled={sel.length !== 2}
                              onClick={() => navigate(`#/compare/${sel[0]}/${sel[1]}`)}><Columns2 size={14} />{t('compare')}</button>
                          </span>
                        )}
                      </div>
                    </td>
                  </tr>
                  {p.interviews.map((iv) => {
                    const st = stageLabel(iv)
                    const open = () => navigate(iv.stage === 'done' ? `#/report/${iv.id}` : `#/upload/${iv.id}`)
                    return (
                      <tr key={iv.id} className="border-b border-ink-700 last:border-b-0 hover:bg-ink-800/50">
                        <td className="px-4 py-2.5">
                          {doneCount >= 2 && (
                            <input type="checkbox" disabled={iv.stage !== 'done'} checked={sel.includes(iv.id)}
                              onChange={() => toggle(p.job_title, iv.id)} className="accent-cyan-500" aria-label={t('compare')} />
                          )}
                        </td>
                        <td className="px-4 py-2.5"><button className="font-medium text-slate-100 hover:underline" dir="auto" onClick={open}>{iv.candidate_label}</button></td>
                        <td className="px-4 py-2.5 text-slate-400"><bdi>{fmtDate(iv.created_at)}</bdi></td>
                        <td className="num px-4 py-2.5 text-slate-400">{iv.question_count}</td>
                        <td className="px-4 py-2.5">
                          <span className="inline-flex items-center gap-1.5 text-slate-300" title={iv.error ?? ''}>
                            <span className="dot" style={{ background: STAGE_DOT[st] }} />{t(tk('st_', st))}
                          </span>
                        </td>
                        <td className="px-4 py-2.5 text-slate-300">{iv.decision ? t(tk('dec_', iv.decision)) : <span className="text-slate-500">—</span>}</td>
                        <td className="whitespace-nowrap px-4 py-1.5 text-end">
                          <button className="btn-ghost !h-7" onClick={open}>
                            {iv.stage === 'done' ? t('open') : iv.stage === 'awaiting_upload' || iv.stage === 'error' ? t('upload') : t('open')}
                          </button>
                          <button className="btn-icon ms-1 !h-7 !w-7" onClick={() => { setDelError(null); setTarget(iv) }}
                            disabled={st === 'processing'} title={st === 'processing' ? t('deleteProcessing') : t('deleteData')}
                            aria-label={`${t('deleteData')} — ${iv.candidate_label}`}>
                            <Trash2 size={14} />
                          </button>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              )
            })}
          </table>
        </div>
      )}      <ConfirmDialog open={target !== null} title={t('deleteTitle')} busy={busy} error={delError}
        body={<><b className="text-slate-200" dir="auto">{target?.candidate_label}</b><br />{t('deleteBody')}</>}
        confirmLabel={t('deleteDo')} onConfirm={confirmDelete} onClose={() => setTarget(null)} />
    </div>
  )
}
