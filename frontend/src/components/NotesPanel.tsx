import { tk, useI18n } from '../i18n'
import type { Decision, Notes } from '../types'

const DECISIONS: Decision[] = ['advance', 'hold', 'reject', 'undecided']

/** General notes + the final decision, which only the human evaluator sets (never pre-filled). */
export default function NotesPanel({ notes, onChange, saveState, isDemo }: {
  notes: Notes; onChange: (n: Notes) => void; saveState: 'idle' | 'saving' | 'saved' | 'error'; isDemo: boolean
}) {
  const { t } = useI18n()
  return (
    <div className="space-y-5">
      <fieldset>
        <legend className="panel-title">{t('finalDecision')}</legend>
        <p className="mt-1 text-xs text-slate-400">{t('humanDecides')} {t('decisionHint')}</p>
        <div className="mt-3 flex flex-wrap gap-2" role="radiogroup">
          {DECISIONS.map((d) => (
            <button key={d} role="radio" aria-checked={notes.decision === d}
              onClick={() => onChange({ ...notes, decision: notes.decision === d ? null : d })}
              className={`rounded-xl border px-4 py-2 text-sm transition ${
                notes.decision === d ? 'border-cyan-400 bg-cyan-500/20 font-semibold text-cyan-100' : 'border-ink-600 text-slate-300 hover:border-cyan-500/60'}`}>
              {t(tk('dec_', d))}
            </button>
          ))}
        </div>
        {!notes.decision && <p className="mt-2 text-xs text-slate-500">{t('dec_none')}</p>}
      </fieldset>
      <label className="block">
        <span className="panel-title">{t('generalNotes')}</span>
        <textarea rows={8} dir="auto" value={notes.general} onChange={(e) => onChange({ ...notes, general: e.target.value })}
          className="mt-2 w-full rounded-xl border border-ink-600 bg-ink-900 px-3 py-2 text-sm text-slate-100 outline-none focus:border-cyan-400" />
      </label>
      <p className="text-xs text-slate-500">
        {saveState === 'saving' ? t('saving') : saveState === 'saved' ? `✓ ${t('saved')}` : saveState === 'error' ? '⚠' : ''}
        {isDemo && <span className="ms-2">{t('demoNotesLocal')}</span>}
      </p>
    </div>
  )
}
