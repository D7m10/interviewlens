import { useState } from 'react'
import { getStatus, mmss, putSegments } from '../api'
import { useI18n } from '../i18n'
import type { Report } from '../types'
import type { Playback } from '../usePlayback'

type Seg = { question_text: string; q_start: number; q_end: number; a_start: number; a_end: number }
const FIELDS = ['q_start', 'q_end', 'a_start', 'a_end'] as const
const LABEL = { q_start: 'qStart', q_end: 'qEnd', a_start: 'aStart', a_end: 'aEnd' } as const

export default function SegmentEditor({ report, pb, onDone, onCancel }:
  { report: Report; pb: Playback; onDone: () => void; onCancel: () => void }) {
  const { t } = useI18n()
  const [segs, setSegs] = useState<Seg[]>(() => report.questions.map((q) => ({
    question_text: q.question_title || q.question_text, q_start: q.q_start, q_end: q.q_end, a_start: q.a_start, a_end: q.a_end,
  })))
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const dur = pb.duration || report.duration_s

  const update = (i: number, patch: Partial<Seg>) => setSegs((s) => s.map((x, k) => (k === i ? { ...x, ...patch } : x)))
  const round = (v: number) => Math.round(v * 10) / 10

  const add = () => {
    const t0 = round(pb.time)
    setSegs((s) => [...s, { question_text: '', q_start: t0, q_end: round(t0 + 3), a_start: round(t0 + 3.5), a_end: round(Math.min(dur, t0 + 40)) }]
      .sort((a, b) => a.q_start - b.q_start))
  }

  async function save() {
    setBusy(true); setError(null)
    try {
      await putSegments(report.job_id, segs)
      for (;;) {
        await new Promise((r) => setTimeout(r, 800))
        const st = await getStatus(report.job_id)
        if (st.stage === 'done') break
        if (st.stage === 'error') throw new Error(st.error || 'Recompute failed')
      }
      onDone()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-3">
      <p className="text-xs text-slate-400">{t('editHint')}</p>
      {segs.map((s, i) => (
        <div key={i} className="rounded-xl border border-ink-700 bg-ink-800/50 p-3">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-cyan-300">Q{i + 1}</span>
            <input value={s.question_text} placeholder={t('questionText')} dir="auto"
              onChange={(e) => update(i, { question_text: e.target.value })}
              className="flex-1 rounded-lg border border-ink-600 bg-ink-900 px-2 py-1 text-sm outline-none focus:border-cyan-400" />
            <button className="btn-danger !px-2 !py-1 text-xs" onClick={() => setSegs((x) => x.filter((_, k) => k !== i))}>{t('remove')}</button>
          </div>
          <div className="mt-2 grid grid-cols-2 gap-2 md:grid-cols-4">
            {FIELDS.map((f) => (
              <label key={f} className="text-[11px] text-slate-400">
                {t(LABEL[f])} <span className="num text-slate-500">({mmss(s[f])})</span>
                <div className="mt-0.5 flex gap-1" dir="ltr">
                  <input type="number" step={0.1} min={0} max={dur} value={s[f]}
                    onChange={(e) => update(i, { [f]: Number(e.target.value) } as Partial<Seg>)}
                    className="num w-full rounded-md border border-ink-600 bg-ink-900 px-2 py-1 text-xs text-slate-100 outline-none focus:border-cyan-400" />
                  <button className="rounded-md bg-ink-700 px-2 text-[11px] text-cyan-200 hover:bg-ink-600"
                    onClick={() => update(i, { [f]: round(pb.time) } as Partial<Seg>)}>{t('now')}</button>
                </div>
              </label>
            ))}
          </div>
        </div>
      ))}
      <div className="flex flex-wrap gap-2">
        <button className="btn-ghost" onClick={add} disabled={busy}>＋ {t('addSegment')} ({mmss(pb.time)})</button>
        <div className="flex-1" />
        <button className="btn-ghost" onClick={onCancel} disabled={busy}>{t('cancel')}</button>
        <button className="btn-primary" onClick={save} disabled={busy || !segs.length}>{busy ? t('recomputing') : t('save')}</button>
      </div>
      {error && <p className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-2 text-sm text-rose-200">{error}</p>}
    </div>
  )
}
