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

/** Distinct hues per question block on the timeline. */
export const Q_COLORS = ['#22d3ee', '#60a5fa', '#a78bfa', '#34d399', '#f472b6', '#facc15', '#fb923c', '#2dd4bf']
