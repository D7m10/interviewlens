import { memo, useEffect, useMemo, useRef } from 'react'
import { mmss } from '../api'
import { useI18n } from '../i18n'
import type { Question, Word } from '../types'
import type { Playback } from '../usePlayback'

function activeIndex(words: Word[], t: number): number {
  let lo = 0, hi = words.length - 1, ans = -1
  while (lo <= hi) {
    const mid = (lo + hi) >> 1
    if (words[mid].s <= t) { ans = mid; lo = mid + 1 } else hi = mid - 1
  }
  return ans >= 0 && t <= words[ans].e + 0.6 ? ans : -1
}

const Words = memo(function Words({ words, questions, labels, onSeek }: { words: Word[]; questions: Question[]; labels: Map<number, { short: string }>; onSeek: (t: number) => void }) {
  const blocks = useMemo(() => {
    // Split words into blocks: [question i heading][question words][answer words]
    const out: { key: string; label?: string; time?: number; items: { w: Word; i: number; role: 'q' | 'a' | 'o' }[] }[] = []
    let cur: (typeof out)[number] = { key: 'start', items: [] }
    let qi = 0
    words.forEach((w, i) => {
      while (qi < questions.length && w.s >= questions[qi].q_start - 0.05) {
        if (cur.items.length) out.push(cur)
        cur = { key: `q${qi}`, label: labels.get(questions[qi].index)?.short ?? `${qi + 1}`, time: questions[qi].q_start, items: [] }
        qi++
      }
      const q = questions[qi - 1]
      const role = q && w.s <= q.q_end + 0.05 ? 'q' : q && w.s <= q.a_end + 0.05 ? 'a' : 'o'
      cur.items.push({ w, i, role })
    })
    if (cur.items.length) out.push(cur)
    return out
  }, [words, questions, labels])

  return (
    <>
      {blocks.map((b) => (
        <div key={b.key} className="mb-3">
          {b.label && (
            <button onClick={() => onSeek(b.time!)} className="mb-1 flex items-center gap-2 text-xs font-semibold text-cyan-400">
              {b.label} <span className="num text-slate-500">{mmss(b.time)}</span>
            </button>
          )}
          <p className="leading-8" dir="auto">
            {b.items.map(({ w, i, role }) => (
              <span key={i} data-i={i} onClick={() => onSeek(w.s)} title={mmss(w.s)}
                className={`word ${role === 'q' ? 'font-medium text-cyan-200' : role === 'a' ? 'text-slate-200' : 'text-slate-500'}`}>
                {w.w}{' '}
              </span>
            ))}
          </p>
        </div>
      ))}
      {!words.length && <p className="text-sm text-slate-500">—</p>}
    </>
  )
})

export type Focus = { q_start: number; q_end: number; a_start: number; a_end: number } | null

export default function Transcript({ words, questions, labels, pb, focus = null }: {
  words: Word[]; questions: Question[]; labels: Map<number, { short: string }>; pb: Playback; focus?: Focus
}) {
  const { t } = useI18n()
  const box = useRef<HTMLDivElement>(null)
  const prev = useRef<HTMLElement | null>(null)
  const idx = activeIndex(words, pb.time)

  // Imperative highlight: avoids re-rendering thousands of words every animation frame.
  useEffect(() => {
    prev.current?.classList.remove('word-active')
    const el = idx >= 0 ? box.current?.querySelector<HTMLElement>(`[data-i="${idx}"]`) : null
    if (el) {
      el.classList.add('word-active')
      const c = box.current!
      const top = el.offsetTop // container is `relative`, so offsetTop is relative to it
      if (top < c.scrollTop + 20 || top > c.scrollTop + c.clientHeight - 40) c.scrollTo({ top: top - c.clientHeight / 3, behavior: 'smooth' })
    }
    prev.current = el ?? null
  }, [idx])

  // Review mode: outline the question + answer window being reviewed and bring it into view.
  useEffect(() => {
    const c = box.current
    if (!c) return
    c.querySelectorAll('.word-focus-q, .word-focus-a').forEach((el) => el.classList.remove('word-focus-q', 'word-focus-a'))
    if (!focus) return
    let first: HTMLElement | null = null
    words.forEach((w, i) => {
      const mid = (w.s + w.e) / 2
      const cls = mid >= focus.q_start - 0.05 && mid <= focus.q_end + 0.05 ? 'word-focus-q'
        : mid >= focus.a_start - 0.05 && mid <= focus.a_end + 0.05 ? 'word-focus-a' : null
      if (!cls) return
      const el = c.querySelector<HTMLElement>(`[data-i="${i}"]`)
      if (el) { el.classList.add(cls); first = first ?? el }
    })
    if (first) c.scrollTo({ top: (first as HTMLElement).offsetTop - 20, behavior: 'smooth' })
  }, [focus, words])

  return (
    <div className="panel p-4">
      <div className="mb-2 flex items-center justify-between">
        <h3 className="panel-title">{t('transcript')}</h3>
        <span className="text-xs text-slate-500">{t('transcriptHint')}</span>
      </div>
      <div ref={box} className="relative max-h-80 overflow-y-auto pe-2 text-sm">
        <Words words={words} questions={questions} labels={labels} onSeek={pb.seek} />
      </div>
    </div>
  )
}
