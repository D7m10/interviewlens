import { useEffect, useRef, useState } from 'react'
import { getInterview, getStatus, uploadRecording } from '../api'
import { tk, useI18n } from '../i18n'
import { navigate } from '../nav'
import type { Interview, JobStatus } from '../types'

const STAGES = ['extracting_audio', 'transcribing', 'segmenting', 'audio_analysis', 'video_analysis',
  'answer_analysis', 'change_detection', 'done']
const ACCEPT = '.mp4,.mov,.webm,.mkv,.mp3,.wav,.m4a'

export default function UploadPage({ interviewId }: { interviewId: string }) {
  const { t } = useI18n()
  const [interview, setInterview] = useState<Interview | null>(null)
  const [drag, setDrag] = useState(false)
  const [uploadPct, setUploadPct] = useState<number | null>(null)
  const [status, setStatus] = useState<JobStatus | null>(null)
  const [error, setError] = useState<string | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    getInterview(interviewId).then((iv) => {
      setInterview(iv)
      if (iv.status?.stage === 'done') navigate(`#/report/${interviewId}`)
      else if (iv.status && !['awaiting_upload', 'error'].includes(iv.status.stage)) setStatus(iv.status)
    }).catch((e) => setError(e.message))
  }, [interviewId])

  const busy = uploadPct !== null || (status !== null && status.stage !== 'error' && status.stage !== 'awaiting_upload')

  async function start(file: File) {
    setError(null); setStatus(null)
    const ext = '.' + (file.name.split('.').pop() || '').toLowerCase()
    if (!ACCEPT.split(',').includes(ext)) { setError(`Unsupported file type: ${ext}`); return }
    if (file.size > 500 * 1024 * 1024) { setError('File is larger than 500 MB.'); return }
    try {
      setUploadPct(0)
      await uploadRecording(interviewId, file, setUploadPct)
      setUploadPct(null)
      setStatus({ job_id: interviewId, stage: 'queued', progress: 0, error: null })
    } catch (e) {
      setUploadPct(null)
      setError((e as Error).message)
    }
  }

  useEffect(() => {
    if (!status || status.stage === 'done' || status.stage === 'error') return
    const id = setInterval(async () => {
      try {
        const s = await getStatus(interviewId)
        setStatus(s)
        if (s.stage === 'done') navigate(`#/report/${interviewId}`)
        if (s.stage === 'error') setError(s.error || 'Processing failed')
      } catch (e) { setError((e as Error).message) }
    }, 1000)
    return () => clearInterval(id)
  }, [status, interviewId])

  const stageIdx = status ? STAGES.indexOf(status.stage) : -1

  return (
    <div className="mx-auto grid max-w-5xl gap-8 py-2 lg:grid-cols-[1fr_1.1fr]">
      <section className="panel p-5">
        <div className="text-xs text-slate-400">{t('jobTitle')}</div>
        <h1 className="text-xl font-bold" dir="auto">{interview?.job_title ?? '…'}</h1>
        <div className="mt-1 text-sm text-slate-300" dir="auto">{t('candidate')}: {interview?.candidate_label}</div>
        <h2 className="panel-title mt-5">{t('questions')}</h2>
        <ol className="mt-2 space-y-2 text-sm">
          {interview?.questions.map((q, i) => (
            <li key={q.id} className="rounded-lg bg-ink-800/60 px-3 py-2">
              <div dir="auto"><span className="text-cyan-300">Q{i + 1}.</span> {q.text}</div>
              {q.expected_points.length > 0 && (
                <ul className="mt-1 list-disc ps-6 text-xs text-slate-400">
                  {q.expected_points.map((p, k) => <li key={k} dir="auto">{p}</li>)}
                </ul>
              )}
            </li>
          ))}
        </ol>
        <p className="mt-4 flex items-start gap-2 text-xs text-slate-400"><span aria-hidden>🔒</span>{t('privacy')}</p>
      </section>

      <section className="panel p-6">
        <h2 className="panel-title mb-4 text-lg">{t('uploadTitle')}</h2>
        {!busy ? (
          <div
            onDragOver={(e) => { e.preventDefault(); setDrag(true) }}
            onDragLeave={() => setDrag(false)}
            onDrop={(e) => { e.preventDefault(); setDrag(false); const f = e.dataTransfer.files[0]; if (f) start(f) }}
            onClick={() => inputRef.current?.click()}
            className={`flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-14 text-center transition ${
              drag ? 'border-cyan-400 bg-cyan-500/10' : 'border-ink-600 hover:border-cyan-500/60'}`}
          >
            <div className="text-5xl">🎥</div>
            <p className="mt-4 font-semibold">{t('dropHere')}</p>
            <p className="mt-1 text-sm text-cyan-300">{t('orBrowse')}</p>
            <p className="mt-4 text-xs text-slate-500">{t('formats')}</p>
            <input ref={inputRef} type="file" accept={ACCEPT} hidden data-testid="file-input"
              onChange={(e) => { const f = e.target.files?.[0]; if (f) start(f); e.target.value = '' }} />
          </div>
        ) : (
          <div>
            <h3 className="font-semibold">{uploadPct !== null ? t('uploading') : t('processing')}</h3>
            <p className="mt-1 text-sm text-slate-400">{t('processingHint')}</p>
            <div className="mt-4 h-2 overflow-hidden rounded-full bg-ink-700">
              <div className="h-full rounded-full bg-gradient-to-r from-cyan-500 to-sky-400 transition-all"
                style={{ width: `${uploadPct !== null ? uploadPct * 100 : status?.progress ?? 0}%` }} />
            </div>
            <ol className="mt-5 space-y-2">
              {STAGES.map((s, i) => {
                const done = stageIdx > i || status?.stage === 'done'
                const active = stageIdx === i
                return (
                  <li key={s} className={`flex items-center gap-3 text-sm ${done ? 'text-cyan-300' : active ? 'text-white' : 'text-slate-500'}`}>
                    <span className={`flex h-5 w-5 items-center justify-center rounded-full text-xs ${
                      done ? 'bg-cyan-500 text-ink-950' : active ? 'border-2 border-cyan-400 animate-pulse' : 'border border-ink-600'}`}>
                      {done ? '✓' : ''}
                    </span>
                    {t(tk('stage_', s))}
                  </li>
                )
              })}
            </ol>
          </div>
        )}
        {error && (
          <div className="mt-4 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-200">
            {error}
            <div className="mt-2"><button className="btn-ghost" onClick={() => { setError(null); setStatus(null) }}>{t('tryAgain')}</button></div>
          </div>
        )}
      </section>
    </div>
  )
}
