import { useI18n } from '../i18n'

export default function Footer() {
  const { t } = useI18n()
  return (
    <footer className="border-t border-ink-700">
      <div className="mx-auto flex max-w-[1500px] flex-col gap-1 px-4 py-3 text-[12px] text-slate-500 md:flex-row md:items-center md:justify-between">
        <p>{t('disclaimer')} {t('humanDecides')}</p>
        <p className="shrink-0">{t('team')}</p>
      </div>
    </footer>
  )
}
