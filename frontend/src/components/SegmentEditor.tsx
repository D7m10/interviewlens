import { MapPin, Plus } from 'lucide-react'
import { useState } from 'react'
import { mmss, putSegments, waitForDone } from '../api'
import { useI18n } from '../i18n'
import type { Report } from '../types'
import type { Playback } from '../usePlayback'

type Seg = { question_id: string | null; question_text: string; q_start: number; q_end: number; a_start: number; a_end: number }
const FIELDS = ['q_start', 'q_end', 'a_start', 'a_end'] as const
const LABEL = { q_start: 'qStart', q_end: 'qEnd', a_start: 'aStart', a_end: 'aEnd' } as const

export default function SegmentEditor({ report, pb, onDone, onCancel }:
  { report: Report; pb: Playback; onDone: () => void; onCancel: () => void }) {
  const { t, lang } = useI18n()
  const [segs, setSegs] = useState<Seg[]>(() => report.questions.map((q) => ({
    question_id: q.question_id, question_text: q.question_id ? '' : (q.question_title || q.question_text),
    q_start: q.q_start, q_end: q.q_end, a_start: q.a_start, a_end: q.a_end,
  })))
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const dur = pb.duration || report.duration_s
  const entered = report.entered_questions
  const used = new Set(segs.map((s) => s.question_id).filter(Boolean))

  const update = (i: number, patch: Partial<Seg>) => setSegs((s) => s.map((x, k) => (k === i ? { ...x, ...patch } : x)))
  const round = (v: number) => Math.round(v * 10) / 10

  const add = (question_id: string | null = null) => {
    const t0 = round(pb.time)
    setSegs((s) => [...s, { question_id, question_text: '', q_start: t0, q_end: round(t0 + 3), a_start: round(t0 + 3.5), a_end: round(Math.min(dur, t0 + 40)) }]
      .sort((a, b) => a.q_start - b.q_start))
  }

  async function save() {
    setBusy(true); setError(null)
    try {
      await putSegments(report.job_id, segs)
      await waitForDone(report.job_id)
      onDone()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const missing = entered.filter((e) => !used.has(e.id))
  return (
    <div className="space-y-3">
      <p className="text-xs text-slate-400">{t('editHint')}</p>
      {missing.length > 0 && (
        <div className="rounded-xl border border-dashed border-ink-600 p-3">
          <div className="mb-2 text-xs text-slate-400">{t('match_not_detected')}</div>
          {missing.map((e) => (
            <div key={e.id} className="flex items-center gap-2 py-1 text-sm">
              <span className="text-cyan-300">{lang === 'ar' ? 'س' : 'Q'}{e.order + 1}</span>
              <span className="flex-1 truncate" dir="auto">{e.text}</span>
              <button className="btn-ghost !px-2 !py-1 text-xs" onClick={() => add(e.id)}><MapPin size={13} />{t('placeHere')} ({mmss(pb.time)})</button>
            </div>
          ))}
        </div>
      )}
      {segs.map((s, i) => (
        <div key={i} className="rounded-xl border border-ink-700 bg-ink-800/50 p-3">
          <div className="flex flex-wrap items-center gap-2">
            <select value={s.question_id ?? ''} aria-label={t('assignTo')}
              onChange={(e) => update(i, { question_id: e.target.value || null })}
              className="max-w-full flex-1 rounded-lg border border-ink-600 bg-ink-900 px-2 py-1 text-sm text-slate-100">
              <option value="">{t('asAdditional')}</option>
              {entered.map((e) => (
                <option key={e.id} value={e.id} disabled={used.has(e.id) && s.question_id !== e.id}>{lang === 'ar' ? 'س' : 'Q'}{e.order + 1} · {e.text}</option>
              ))}
            </select>
            <button className="btn-danger !px-2 !py-1 text-xs" onClick={() => setSegs((x) => x.filter((_, k) => k !== i))}>{t('remove')}</button>
          </div>
          {!s.question_id && (
            <input value={s.question_text} placeholder={t('questionText')} dir="auto"
              onChange={(e) => update(i, { question_text: e.target.value })}
              className="mt-2 w-full rounded-lg border border-ink-600 bg-ink-900 px-2 py-1 text-sm outline-none focus:border-cyan-400" />
          )}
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
        <button className="btn-ghost" onClick={() => add()} disabled={busy}><Plus size={14} />{t('addSegment')} ({mmss(pb.time)})</button>
        <div className="flex-1" />
        <button className="btn-ghost" onClick={onCancel} disabled={busy}>{t('cancel')}</button>
        <button className="btn-primary" onClick={save} disabled={busy || !segs.length}>{busy ? t('recomputing') : t('save')}</button>
      </div>
      {error && <p className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-2 text-sm text-rose-200">{error}</p>}
    </div>
  )
}
