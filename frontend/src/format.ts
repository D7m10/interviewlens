export function fmtMetric(metric: string, v: unknown): string {
  if (typeof v !== 'number' || !isFinite(v)) return '–'
  switch (metric) {
    case 'speech_rate_wpm': return `${Math.round(v)}`
    case 'answer_duration_s': return `${Math.round(v)} s`
    case 'silence_before_s': return `${v.toFixed(1)} s`
    case 'head_movement': return v.toFixed(2)
    case 'loudness_mean_db': return `${v.toFixed(1)} dB`
    default: return v.toFixed(1)
  }
}

/**
 * Label of a located question by the company's entered order (Q3 / س3), or "Extra 1" / "سؤال إضافي 1" for
 * questions that were not in the list — never by its position in the recording.
 */
export function questionLabels(report: { questions: { index: number; question_id: string | null; question_title?: string; question_text: string }[];
  entered_questions: { id: string; order: number; text: string; segment_index: number | null }[] }, lang: 'ar' | 'en') {
  const out = new Map<number, { short: string; title: string }>()
  report.entered_questions.forEach((e) => {
    if (e.segment_index != null) out.set(e.segment_index, { short: `${lang === 'ar' ? 'س' : 'Q'}${e.order + 1}`, title: e.text })
  })
  let extra = 0
  report.questions.forEach((q) => {
    if (out.has(q.index)) return
    extra += 1
    const short = report.entered_questions.length ? (lang === 'ar' ? `إضافي ${extra}` : `Extra ${extra}`) : `${lang === 'ar' ? 'س' : 'Q'}${extra}`
    out.set(q.index, { short, title: q.question_title || q.question_text })
  })
  return out
}

export const shortTitle = (s: string, n = 28) => (s.length <= n ? s : `${s.slice(0, n - 1)}…`)

export const num =(v: unknown): number | null => (typeof v === 'number' && isFinite(v) ? v : null)

export const ARROWS: Record<string, string> = { up: '↑', down: '↓', same: '=', na: '' }
export const ARROW_CLASS: Record<string, string> = {
  up: 'text-amber-300', down: 'text-sky-300', same: 'text-slate-500', na: 'text-slate-600',
}

/** Status colors (muted): answered green, partial amber, not answered red, not detected / additional gray. */
export const MATCH_COLOR: Record<string, string> = {
  answered: '#2f855a', partial: '#c98a1a', not_answered: '#c53030', not_detected: '#a1a1aa', additional: '#a1a1aa',
  no_answer: '#6d4bb5',
}
export const MATCH_CHIP: Record<string, string> = {
  answered: 'bg-emerald-600/10 text-emerald-800', partial: 'bg-amber-400/15 text-amber-200',
  not_answered: 'bg-rose-500/10 text-rose-200', not_detected: 'bg-ink-800 text-slate-400',
  no_answer: 'bg-violet-500/10 text-violet-200',
}
export const POINT_ICON: Record<string, { icon: string; cls: string }> = {
  covered: { icon: '✓', cls: 'bg-emerald-600 text-white' },
  partial: { icon: '–', cls: 'bg-amber-400 text-white' },
  not_covered: { icon: '✕', cls: 'bg-ink-700 text-slate-400' },
}