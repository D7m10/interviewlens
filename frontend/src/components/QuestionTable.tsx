import { mmss } from '../api'
import { ARROW_CLASS, ARROWS, fmtMetric, MATCH_CHIP } from '../format'
import { tk, useI18n } from '../i18n'
import type { Question, Report } from '../types'
import type { Playback } from '../usePlayback'
import { orderedItems } from './QuestionCards'

function Cell({ q, metric }: { q: Question; metric: string }) {
  const ind = q.indicators?.[metric] ?? 'na'
  return (
    <span className="num inline-flex items-center gap-1">
      {fmtMetric(metric, q.metrics[metric])}
      <span className={`font-bold ${ARROW_CLASS[ind]}`}>{ARROWS[ind]}</span>
    </span>
  )
}

export default function QuestionTable({ report, pb }: { report: Report; pb: Playback }) {
  const { t, lang } = useI18n()
  return (
    <div>
      <p className="mb-3 text-xs text-slate-400">{t('perQuestionHint')}</p>
      <div className="overflow-x-auto rounded-xl border border-ink-700">
        <table className="w-full text-sm">
          <thead className="bg-ink-800 text-xs text-slate-300">
            <tr className="[&>th]:px-3 [&>th]:py-2 [&>th]:text-start [&>th]:font-medium">
              <th>#</th><th>{t('question')}</th><th>{t('colAnswered')}</th><th>{t('colPoints')}</th>
              <th>{t('colSilence')}</th><th>{t('colRate')}</th><th>{t('colPattern')}</th>
            </tr>
          </thead>
          <tbody>
            {orderedItems(report).map((it) => {
              const q = it.q
              const label = it.kind === 'entered' ? `${lang === 'ar' ? 'س' : 'Q'}${it.order + 1}` : '+'
              const title = it.kind === 'entered' ? it.text : q!.question_title || q!.question_text
              const status = q ? q.match_status : 'not_detected'
              const active = q && pb.time >= q.q_start && pb.time <= q.a_end
              return (
                <tr key={it.kind === 'entered' ? it.id : `a${q!.index}`} onClick={() => q && pb.seek(q.q_start)}
                  className={`border-t border-ink-700/70 transition ${q ? 'cursor-pointer hover:bg-ink-800/70' : 'opacity-70'} ${active ? 'bg-cyan-500/10' : ''}`}>
                  <td className="px-3 py-2.5 align-top">
                    <div className="font-semibold text-cyan-300">{label}</div>
                    <div className="num text-[11px] text-slate-500">{q ? mmss(q.q_start) : '—'}</div>
                  </td>
                  <td className="max-w-[260px] px-3 py-2.5 align-top">
                    <div className="line-clamp-2" dir="auto">{title}</div>
                    {it.kind === 'additional' && <span className="chip mt-1 bg-slate-500/20 text-slate-300">{t('additionalQuestion')}</span>}
                  </td>
                  <td className="px-3 py-2.5 align-top"><span className={`chip ${MATCH_CHIP[status]}`}>{t(tk('match_', status))}</span></td>
                  <td className="num px-3 py-2.5 align-top">{q && q.points_total ? `${q.points_covered}/${q.points_total}` : '–'}</td>
                  <td className="px-3 py-2.5 align-top">{q ? <Cell q={q} metric="silence_before_s" /> : '–'}</td>
                  <td className="px-3 py-2.5 align-top">
                    {q ? <><Cell q={q} metric="speech_rate_wpm" />
                      <div className="text-[11px] text-slate-400">{t(tk('rate_', q.labels?.speech_rate ?? 'na'))}</div></> : '–'}
                  </td>
                  <td className="px-3 py-2.5 align-top">
                    {q && <span className={`chip ${q.labels?.answer_pattern === 'fragmented' ? 'bg-amber-500/15 text-amber-200' :
                      q.labels?.answer_pattern === 'organized' ? 'bg-cyan-500/15 text-cyan-200' : 'bg-ink-700 text-slate-200'}`}>
                      {t(tk('pattern_', q.labels?.answer_pattern ?? 'somewhat_organized'))}
                    </span>}
                  </td>
                </tr>
              )
            })}
            <tr className="border-t border-ink-600 bg-ink-850 text-xs text-slate-400">
              <td className="px-3 py-2" colSpan={4}>{t('baseline')} (median)</td>
              <td className="num px-3 py-2">{fmtMetric('silence_before_s', report.baseline?.silence_before_s)}</td>
              <td className="num px-3 py-2">{fmtMetric('speech_rate_wpm', report.baseline?.speech_rate_wpm)}</td>
              <td />
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  )
}
