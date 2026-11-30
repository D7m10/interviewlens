import type { JobStatus, Report } from './types'

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let msg = `${res.status} ${res.statusText}`
    try {
      const body = await res.json()
      if (body?.detail) msg = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
    } catch { /* not json */ }
    throw new Error(msg)
  }
  return res.json() as Promise<T>
}

export function uploadFile(file: File, onProgress: (f: number) => void): Promise<{ job_id: string }> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', '/api/jobs')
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

export const getStatus = (id: string) => fetch(`/api/jobs/${id}`).then((r) => json<JobStatus>(r))
export const getReport = (id: string) =>
  fetch(id === 'demo' ? '/api/demo' : `/api/jobs/${id}/report`).then((r) => json<Report>(r))
export const putSegments = (id: string, segments: unknown[]) =>
  fetch(`/api/jobs/${id}/segments`, {
    method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ segments }),
  }).then((r) => json<{ job_id: string }>(r))
export const deleteJob = (id: string) => fetch(`/api/jobs/${id}`, { method: 'DELETE' }).then((r) => json<{ deleted: boolean }>(r))
export const exportUrl = (id: string, lang: string) =>
  id === 'demo' ? `/api/demo/export?lang=${lang}` : `/api/jobs/${id}/export?lang=${lang}`

export function mmss(t: number | null | undefined): string {
  if (t == null || !isFinite(t)) return '--:--'
  const s = Math.max(0, Math.round(t))
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`
}
