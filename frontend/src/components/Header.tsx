import { useI18n } from '../i18n'

export default function Header() {
  const { lang, setLang, t } = useI18n()
  return (
    <header className="sticky top-0 z-30 border-b border-ink-700/60 bg-ink-950/80 backdrop-blur">
      <div className="mx-auto flex max-w-[1500px] items-center justify-between gap-4 px-4 py-3">
        <a href="#/" className="flex items-center gap-3">
          <img src="/favicon.svg" alt="" className="h-9 w-9" />
          <div>
            <div className="text-lg font-bold tracking-tight">
              Interview<span className="text-cyan-400">Lens</span>
            </div>
            <div className="text-xs text-slate-400">{t('appTagline')}</div>
          </div>
        </a>
        <div className="flex items-center gap-2" role="group" aria-label="Language">
          {(['ar', 'en'] as const).map((l) => (
            <button
              key={l}
              onClick={() => setLang(l)}
              className={`rounded-lg px-3 py-1.5 text-sm font-medium transition ${
                lang === l ? 'bg-cyan-500 text-ink-950' : 'text-slate-300 hover:text-cyan-200'
              }`}
            >
              {l === 'ar' ? 'العربية' : 'English'}
            </button>
          ))}
        </div>
      </div>
    </header>
  )
}
