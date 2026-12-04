import { AlertTriangle, CheckCircle2, X } from 'lucide-react'
import { useEffect, useState, type ReactNode } from 'react'
import { useI18n } from '../i18n'

/** Accessible confirmation modal (replaces window.confirm). */
export function ConfirmDialog({ open, title, body, confirmLabel, busy, error, onConfirm, onClose }: {
  open: boolean; title: string; body: ReactNode; confirmLabel: string; busy?: boolean; error?: string | null
  onConfirm: () => void; onClose: () => void
}) {
  const { t } = useI18n()
  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape' && !busy) onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, busy, onClose])
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 p-4" onClick={() => !busy && onClose()}>
      <div role="alertdialog" aria-modal="true" aria-labelledby="dlg-title" onClick={(e) => e.stopPropagation()}
        className="w-full max-w-md rounded-lg border border-ink-700 bg-ink-900 p-5 shadow-xl">
        <div className="flex items-start gap-3">
          <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-rose-500/10 text-rose-300">
            <AlertTriangle size={16} />
          </span>
          <div className="min-w-0 flex-1">
            <h2 id="dlg-title" className="text-base font-semibold text-slate-100">{title}</h2>
            <div className="mt-1.5 text-sm leading-relaxed text-slate-400">{body}</div>
            {error && <p className="mt-3 rounded-md border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-sm text-rose-200">{error}</p>}
          </div>
        </div>
        <div className="mt-5 flex justify-end gap-2">
          <button className="btn-ghost" onClick={onClose} disabled={busy}>{t('cancel')}</button>
          <button className="btn-danger-solid" onClick={onConfirm} disabled={busy} autoFocus>{busy ? t('deleting') : confirmLabel}</button>
        </div>
      </div>
    </div>
  )
}

const EVENT = 'il-toast'

/** Show a short message in the corner (any component, no context needed). */
export function toast(message: string) {
  window.dispatchEvent(new CustomEvent(EVENT, { detail: message }))
}

export function ToastHost() {
  const [items, setItems] = useState<{ id: number; text: string }[]>([])
  useEffect(() => {
    const on = (e: Event) => {
      const id = Date.now() + Math.random()
      setItems((x) => [...x, { id, text: (e as CustomEvent<string>).detail }])
      window.setTimeout(() => setItems((x) => x.filter((i) => i.id !== id)), 3500)
    }
    window.addEventListener(EVENT, on)
    return () => window.removeEventListener(EVENT, on)
  }, [])
  return (
    <div className="pointer-events-none fixed bottom-4 start-1/2 z-50 flex -translate-x-1/2 flex-col gap-2 rtl:translate-x-1/2" aria-live="polite">
      {items.map((i) => (
        <div key={i.id} className="pointer-events-auto flex items-center gap-2 rounded-md bg-slate-100 px-3.5 py-2 text-sm text-ink-950 shadow-lg">
          <CheckCircle2 size={15} />{i.text}
          <button className="opacity-60 hover:opacity-100" onClick={() => setItems((x) => x.filter((y) => y.id !== i.id))} aria-label="close"><X size={14} /></button>
        </div>
      ))}
    </div>
  )
}
