import { mmss } from '../api'
import { useI18n } from '../i18n'
import type { Report } from '../types'
import type { Playback } from '../usePlayback'

export default function Player({ report, pb }: { report: Report; pb: Playback }) {
  const { t } = useI18n()
  const current = report.questions.find((q) => pb.time >= q.q_start && pb.time <= q.a_end)

  if (!pb.virtual) {
    return (
      <div className="overflow-hidden rounded-2xl border border-ink-700 bg-black">
        <video
          ref={pb.videoRef}
          src={report.media_url ?? undefined}
          controls
          preload="metadata"
          playsInline
          className={`w-full ${report.has_video ? 'aspect-video' : 'h-24'} bg-black`}
        />
      </div>
    )
  }
  return (
    <div className="flex aspect-video flex-col items-center justify-center gap-4 rounded-2xl border border-ink-700 bg-gradient-to-br from-ink-850 to-ink-950 p-6 text-center">
      <div className="num text-5xl font-semibold text-cyan-300">{mmss(pb.time)}</div>
      <div className="min-h-12 max-w-lg text-lg text-slate-200">
        {current ? (current.question_title || current.question_text) : ''}
      </div>
      <button className="btn-primary" onClick={pb.toggle}>{pb.playing ? `❚❚ ${t('pause')}` : `▶ ${t('play')}`}</button>
      <p className="text-xs text-slate-500">{t('noMedia')}</p>
    </div>
  )
}
