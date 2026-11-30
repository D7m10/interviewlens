import { mmss } from '../api'
import { ARROW_CLASS, ARROWS, fmtMetric } from '../format'
import { tk, useI18n } from '../i18n'
import type { Question, Report } from '../types'
import type { Playback } from '../usePlayback'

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
  const { t } = useI18n()
  const video = report.has_video && report.questions.some((q) => q.metrics.head_movement != null)
  return (
    <div>
      <p className="mb-3 text-xs text-slate-400">{t('perQuestionHint')}</p>
      <div className="overflow-x-auto rounded-xl border border-ink-700">
        <table className="w-full text-sm">
          <thead className="bg-ink-800 text-xs text-slate-300">
            <tr className="[&>th]:px-3 [&>th]:py-2 [&>th]:text-start [&>th]:font-medium">
              <th>#</th><th>{t('question')}</th><th>{t('colRate')}</th><th>{t('colSilence')}</th>
              <th>{t('colFillers')}</th>
              {video && <th>{t('colMovement')}</th>}
              <th>{t('colPattern')}</th>
            </tr>
          </thead>
          <tbody>
            {report.questions.map((q, i) => {
              const active = pb.time >= q.q_start && pb.time <= q.a_end
              return (
                <tr key={q.index} onClick={() => pb.seek(q.q_start)}
                  className={`cursor-pointer border-t border-ink-700/70 transition hover:bg-ink-800/70 ${active ? 'bg-cyan-500/10' : ''}`}>
                  <td className="px-3 py-2.5 align-top">
                    <div className="font-semibold text-cyan-300">Q{i + 1}</div>
                    <div className="num text-[11px] text-slate-500">{mmss(q.q_start)}</div>
                  </td>
                  <td className="max-w-[260px] px-3 py-2.5 align-top">
                    <div className="line-clamp-2" dir="auto">{q.question_title || q.question_text}</div>
                    {q.content?.question_type && (
                      <span className="chip mt-1 bg-ink-700 text-slate-300">{t(tk('type_', q.content.question_type))}</span>
                    )}
                  </td>
                  <td className="px-3 py-2.5 align-top">
                    <Cell q={q} metric="speech_rate_wpm" />
                    <div className="text-[11px] text-slate-400">{t(tk('rate_', q.labels?.speech_rate ?? 'na'))}</div>
                  </td>
                  <td className="px-3 py-2.5 align-top"><Cell q={q} metric="silence_before_s" /></td>
                  <td className="px-3 py-2.5 align-top"><Cell q={q} metric="fillers_per_100_words" /></td>
                  {video && <td className="px-3 py-2.5 align-top text-xs">
                    <div><Cell q={q} metric="head_movement" /></div>
                    <div className="text-slate-400"><Cell q={q} metric="gaze_away_ratio" /></div>
                  </td>}
                  <td className="px-3 py-2.5 align-top">
                    <span className={`chip ${q.labels?.answer_pattern === 'fragmented' ? 'bg-amber-500/15 text-amber-200' :
                      q.labels?.answer_pattern === 'organized' ? 'bg-cyan-500/15 text-cyan-200' : 'bg-ink-700 text-slate-200'}`}>
                      {t(tk('pattern_', q.labels?.answer_pattern ?? 'somewhat_organized'))}
                    </span>
                  </td>
                </tr>
              )
            })}
            {report.baseline && (
              <tr className="border-t border-ink-600 bg-ink-850 text-xs text-slate-400">
                <td className="px-3 py-2" colSpan={2}>{t('baseline')} (median)</td>
                <td className="num px-3 py-2">{fmtMetric('speech_rate_wpm', report.baseline.speech_rate_wpm)}</td>
                <td className="num px-3 py-2">{fmtMetric('silence_before_s', report.baseline.silence_before_s)}</td>
                <td className="num px-3 py-2">{fmtMetric('fillers_per_100_words', report.baseline.fillers_per_100_words)}</td>
                {video && <td className="num px-3 py-2">{fmtMetric('head_movement', report.baseline.head_movement)} · {fmtMetric('gaze_away_ratio', report.baseline.gaze_away_ratio)}</td>}
                <td />
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
