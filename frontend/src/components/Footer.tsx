import { useI18n } from '../i18n'

export default function Footer() {
  const { t } = useI18n()
  return (
    <footer className="border-t border-ink-700/60 bg-ink-950/70">
      <div className="mx-auto flex max-w-[1500px] flex-col gap-1 px-4 py-4 text-sm text-slate-400 md:flex-row md:items-center md:justify-between">
        <p className="flex items-start gap-2">
          <span aria-hidden className="text-cyan-400">ⓘ</span>
          <span>{t('disclaimer')} <b className="text-slate-300">{t('humanDecides')}</b></span>
        </p>
        <p className="shrink-0 text-xs text-slate-500">{t('team')}</p>
      </div>
    </footer>
  )
}
