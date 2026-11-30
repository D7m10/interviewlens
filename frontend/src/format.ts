export function fmtMetric(metric: string, v: unknown): string {
  if (typeof v !== 'number' || !isFinite(v)) return '–'
  switch (metric) {
    case 'gaze_away_ratio': return `${Math.round(v * 100)}%`
    case 'speech_rate_wpm': return `${Math.round(v)}`
    case 'answer_duration_s': return `${Math.round(v)} s`
    case 'silence_before_s': return `${v.toFixed(1)} s`
    case 'head_movement': return v.toFixed(2)
    case 'loudness_mean_db': return `${v.toFixed(1)} dB`
    default: return v.toFixed(1)
  }
}

export const num = (v: unknown): number | null => (typeof v === 'number' && isFinite(v) ? v : null)

export const ARROWS: Record<string, string> = { up: '↑', down: '↓', same: '=', na: '' }
export const ARROW_CLASS: Record<string, string> = {
  up: 'text-amber-300', down: 'text-sky-300', same: 'text-slate-500', na: 'text-slate-600',
}

/** Timeline / chip colors by question-answer match status (additional questions are neutral). */
export const MATCH_COLOR: Record<string, string> = {
  answered: '#22d3ee', partial: '#fbbf24', not_answered: '#fb7185', not_detected: '#64748b', additional: '#94a3b8',
}
export const MATCH_CHIP: Record<string, string> = {
  answered: 'bg-cyan-500/15 text-cyan-200', partial: 'bg-amber-400/15 text-amber-200',
  not_answered: 'bg-rose-500/15 text-rose-200', not_detected: 'bg-slate-500/20 text-slate-300',
}
export const POINT_ICON: Record<string, { icon: string; cls: string }> = {
  covered: { icon: '✓', cls: 'bg-cyan-500 text-ink-950' },
  partial: { icon: '◐', cls: 'bg-amber-400 text-ink-950' },
  not_covered: { icon: '✕', cls: 'bg-rose-500/80 text-white' },
}
