import { Pause, Play } from 'lucide-react'
import { mmss } from '../api'
import { useI18n } from '../i18n'
import type { Report } from '../types'
import type { Playback } from '../usePlayback'

export default function Player({ report, pb }: { report: Report; pb: Playback }) {
  const { t } = useI18n()
  const current = report.questions.find((q) => pb.time >= q.q_start && pb.time <= q.a_end)

  if (!pb.virtual) {
    return (
      <div className="overflow-hidden rounded-lg border border-ink-700 bg-black">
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
    <div className="flex aspect-video flex-col items-center justify-center gap-3 rounded-lg border border-ink-700 bg-ink-800 p-6 text-center">
      <div className="num text-4xl font-medium tracking-tight text-slate-100">{mmss(pb.time)}</div>
      <div className="min-h-10 max-w-lg text-[15px] text-slate-300" dir="auto">
        {current ? (current.question_title || current.question_text) : ''}
      </div>
      <button className="btn-primary" onClick={pb.toggle}>{pb.playing ? <Pause size={14} /> : <Play size={14} />}{pb.playing ? t('pause') : t('play')}</button>
      <p className="text-[12px] text-slate-500">{t('noMedia')}</p>
    </div>
  )
}
