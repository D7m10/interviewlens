import { ChevronDown, ChevronUp, Plus, X } from 'lucide-react'
import { tk, useI18n } from '../i18n'
import type { QType, QuestionDef } from '../types'

const TYPES: QType[] = ['personal', 'technical', 'behavioral', 'other']

export const emptyQuestion = (): QuestionDef => ({ text: '', type: 'behavioral', expected_points: [] })

/** Ordered list of questions with type and expected points (add / remove / reorder). */
export default function QuestionsEditor({ value, onChange }: { value: QuestionDef[]; onChange: (q: QuestionDef[]) => void }) {
  const { t, lang } = useI18n()
  const set = (i: number, patch: Partial<QuestionDef>) => onChange(value.map((q, k) => (k === i ? { ...q, ...patch } : q)))
  const move = (i: number, d: -1 | 1) => {
    const j = i + d
    if (j < 0 || j >= value.length) return
    const next = [...value]
    ;[next[i], next[j]] = [next[j], next[i]]
    onChange(next)
  }
  return (
    <div className="space-y-3">
      {value.map((q, i) => (
        <div key={i} className="rounded-md border border-ink-700 bg-ink-900 p-3">
          <div className="flex items-start gap-2">
            <span className="num mt-2 w-7 shrink-0 text-[12px] font-semibold text-slate-500">{lang === 'ar' ? 'س' : 'Q'}{i + 1}</span>
            <div className="flex-1 space-y-2">
              <input value={q.text} dir="auto" placeholder={t('questionText')} aria-label={t('questionText')}
                onChange={(e) => set(i, { text: e.target.value })}
                className="w-full rounded-lg border border-ink-600 bg-ink-900 px-3 py-2 text-sm outline-none focus:border-cyan-400" />
              <div className="grid gap-2 md:grid-cols-[160px_1fr]">
                <label className="text-xs text-slate-400">{t('questionType')}
                  <select value={q.type} onChange={(e) => set(i, { type: e.target.value as QType })}
                    className="mt-1 w-full rounded-lg border border-ink-600 bg-ink-900 px-2 py-1.5 text-sm text-slate-100">
                    {TYPES.map((ty) => <option key={ty} value={ty}>{t(tk('type_', ty))}</option>)}
                  </select>
                </label>
                <label className="text-xs text-slate-400">{t('expectedPoints')}
                  <textarea rows={Math.max(2, q.expected_points.length + 1)} dir="auto" placeholder={t('expectedPointsHint')}
                    value={q.expected_points.join('\n')}
                    onChange={(e) => set(i, { expected_points: e.target.value.split('\n') })}
                    className="mt-1 w-full rounded-lg border border-ink-600 bg-ink-900 px-2 py-1.5 text-sm text-slate-100 outline-none focus:border-cyan-400" />
                </label>
              </div>
            </div>
            <div className="flex shrink-0 flex-col gap-1">
              <button type="button" className="rounded-md bg-ink-700 px-2 py-1 text-xs hover:bg-ink-600 disabled:opacity-30" disabled={i === 0}
                onClick={() => move(i, -1)} title={t('moveUp')} aria-label={t('moveUp')}><ChevronUp size={15} /></button>
              <button type="button" className="rounded-md bg-ink-700 px-2 py-1 text-xs hover:bg-ink-600 disabled:opacity-30" disabled={i === value.length - 1}
                onClick={() => move(i, 1)} title={t('moveDown')} aria-label={t('moveDown')}><ChevronDown size={15} /></button>
              <button type="button" className="rounded-md bg-rose-500/15 px-2 py-1 text-xs text-rose-200 hover:bg-rose-500/25 disabled:opacity-30"
                disabled={value.length === 1} onClick={() => onChange(value.filter((_, k) => k !== i))} title={t('remove')} aria-label={t('remove')}><X size={15} /></button>
            </div>
          </div>
        </div>
      ))}
      <button type="button" className="btn-ghost" onClick={() => onChange([...value, emptyQuestion()])}><Plus size={14} />{t('addQuestion')}</button>
    </div>
  )
}

/** Trim and drop empty points / questions before sending to the API. */
export const cleanQuestions = (qs: QuestionDef[]): QuestionDef[] =>
  qs.map((q) => ({ ...q, text: q.text.trim(), expected_points: q.expected_points.map((p) => p.trim()).filter(Boolean) }))
    .filter((q) => q.text)
