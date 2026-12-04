import type { Interview, JobStatus, Notes, Position, QuestionDef, Report, Template } from './types'

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let msg = `${res.status} ${res.statusText}`
    try {
      const body = await res.json()
      if (body?.detail) {
        msg = typeof body.detail === 'string' ? body.detail
          : Array.isArray(body.detail) ? body.detail.map((d: any) => d.msg?.replace(/^Value error, /, '')).join('; ')
            : JSON.stringify(body.detail)
      }
    } catch { /* not json */ }
    throw new Error(msg)
  }
  return res.json() as Promise<T>
}

const send = (method: string, url: string, body: unknown) =>
  fetch(url, { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })

export function uploadRecording(interviewId: string, file: File, onProgress: (f: number) => void): Promise<{ job_id: string }> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', `/api/interviews/${interviewId}/recording`)
    xhr.upload.onprogress = (e) => e.lengthComputable && onProgress(e.loaded / e.total)
    xhr.onload = () => {
      let body: any = null
      try { body = JSON.parse(xhr.responseText) } catch { /* ignore */ }
      if (xhr.status >= 200 && xhr.status < 300) resolve(body)
      else reject(new Error(body?.detail || `Upload failed (${xhr.status})`))
    }
    xhr.onerror = () => reject(new Error('Network error — is the backend running on port 8000?'))
    const fd = new FormData()
    fd.append('file', file)
    xhr.send(fd)
  })
}

export type InterviewCreate = {
  job_title: string; language: 'ar' | 'en' | 'auto'; candidate_label: string; criteria: string
  questions: QuestionDef[]; consent: boolean
}

export const createInterview = (body: InterviewCreate) =>
  send('POST', '/api/interviews', body).then((r) => json<{ interview_id: string }>(r))
export const getInterview = (id: string) => fetch(`/api/interviews/${id}`).then((r) => json<Interview>(r))
export const putQuestions = (id: string, questions: QuestionDef[]) =>
  send('PUT', `/api/interviews/${id}/questions`, { questions }).then((r) => json<{ realigning: boolean }>(r))
export const getNotes = (id: string) => fetch(`/api/interviews/${id}/notes`).then((r) => json<Notes>(r))
export const putNotes = (id: string, notes: Notes) => send('PUT', `/api/interviews/${id}/notes`, notes).then((r) => json<Notes>(r))
export const getPositions = () => fetch('/api/positions').then((r) => json<Position[]>(r))
export const getTemplates = () => fetch('/api/question-templates').then((r) => json<Template[]>(r))
export const saveTemplate = (t: { name: string; job_title: string; questions: QuestionDef[] }) =>
  send('POST', '/api/question-templates', t).then((r) => json<Template>(r))
export const deleteTemplate = (id: string) => fetch(`/api/question-templates/${id}`, { method: 'DELETE' }).then((r) => json(r))

export const getStatus = (id: string) => fetch(`/api/jobs/${id}`).then((r) => json<JobStatus>(r))
export const getReport = (id: string) =>
  fetch(id === 'demo' ? '/api/demo' : `/api/jobs/${id}/report`).then((r) => json<Report>(r))
export const putSegments = (id: string, segments: unknown[]) =>
  send('PUT', `/api/jobs/${id}/segments`, { segments }).then((r) => json<{ job_id: string }>(r))
export const deleteJob = (id: string) => fetch(`/api/interviews/${id}`, { method: 'DELETE' }).then((r) => json<{ deleted: boolean }>(r))
export const exportUrl = (id: string, lang: string) =>
  id === 'demo' ? `/api/demo/export?lang=${lang}` : `/api/jobs/${id}/export?lang=${lang}`

export async function waitForDone(id: string, onStatus?: (s: JobStatus) => void): Promise<void> {
  for (;;) {
    await new Promise((r) => setTimeout(r, 900))
    const st = await getStatus(id)
    onStatus?.(st)
    if (st.stage === 'done') return
    if (st.stage === 'error') throw new Error(st.error || 'Processing failed')
  }
}

export function mmss(t: number | null | undefined): string {
  if (t == null || !isFinite(t)) return '--:--'
  const s = Math.max(0, Math.round(t))
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`
}
