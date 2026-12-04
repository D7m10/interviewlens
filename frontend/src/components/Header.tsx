import { useEffect, useState } from 'react'
import { useI18n } from '../i18n'

const NAV = [
  { href: '#/', key: 'navInterviews', match: (h: string) => h === '#/' || h === '' || h.startsWith('#/report') || h.startsWith('#/upload') || h.startsWith('#/compare') },
  { href: '#/new', key: 'navNew', match: (h: string) => h.startsWith('#/new') },
  { href: '#/demo', key: 'navDemo', match: (h: string) => h.startsWith('#/demo') },
] as const

export default function Header() {
  const { lang, setLang, t } = useI18n()
  const [hash, setHash] = useState(window.location.hash || '#/')
  useEffect(() => {
    const on = () => setHash(window.location.hash || '#/')
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])
  return (
    <header className="sticky top-0 z-30 border-b border-ink-700 bg-ink-900">
      <div className="mx-auto flex h-12 max-w-[1500px] items-center gap-6 px-4">
        <a href="#/" className="text-[15px] font-semibold tracking-tight text-slate-100" dir="ltr">InterviewLens</a>
        <nav className="flex h-full items-stretch gap-1 overflow-x-auto text-[13px]">
          {NAV.map((n) => {
            const active = n.match(hash)
            return (
              <a key={n.href} href={n.href}
                className={`flex shrink-0 items-center border-b-2 px-2 transition-colors ${active ? 'border-cyan-500 font-medium text-slate-100' : 'border-transparent text-slate-400 hover:text-slate-100'}`}>
                {t(n.key)}
              </a>
            )
          })}
        </nav>
        <div className="ms-auto flex items-center rounded-md border border-ink-700 p-0.5 text-[12px]" role="group" aria-label="Language">
          {(['ar', 'en'] as const).map((l) => (
            <button key={l} onClick={() => setLang(l)}
              className={`rounded px-2 py-0.5 transition-colors ${lang === l ? 'bg-ink-800 font-medium text-slate-100' : 'text-slate-400 hover:text-slate-100'}`}>
              {l === 'ar' ? 'عربي' : 'EN'}
            </button>
          ))}
        </div>
      </div>
    </header>
  )
}
