import { useEffect, useState } from 'react'
import Header from './components/Header'
import Footer from './components/Footer'
import { ToastHost } from './components/Dialogs'
import DashboardPage from './pages/DashboardPage'
import NewInterviewPage from './pages/NewInterviewPage'
import UploadPage from './pages/UploadPage'
import ReportPage from './pages/ReportPage'
import ComparePage from './pages/ComparePage'

// Minimal hash router: #/ (dashboard), #/new, #/upload/<id>, #/report/<id>, #/demo, #/compare/<a>/<b>
function useHashRoute() {
  const [hash, setHash] = useState(() => window.location.hash || '#/')
  useEffect(() => {
    const onChange = () => { setHash(window.location.hash || '#/'); window.scrollTo(0, 0) }
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return hash
}

const ID = '([a-f0-9]{32})'

export default function App() {
  const hash = useHashRoute()
  let page = <DashboardPage />
  let m: RegExpMatchArray | null
  if (hash.startsWith('#/new')) page = <NewInterviewPage />
  else if (hash.startsWith('#/demo')) page = <ReportPage key="demo" jobId="demo" />
  else if ((m = hash.match(new RegExp(`^#/upload/${ID}`)))) page = <UploadPage key={m[1]} interviewId={m[1]} />
  else if ((m = hash.match(new RegExp(`^#/report/${ID}`)))) page = <ReportPage key={m[1]} jobId={m[1]} />
  else if ((m = hash.match(new RegExp(`^#/compare/${ID}/${ID}`)))) page = <ComparePage key={m[1] + m[2]} a={m[1]} b={m[2]} />

  return (
    <div className="flex min-h-screen flex-col">
      <Header />
      <main className="mx-auto w-full max-w-[1500px] flex-1 px-4 py-6">{page}</main>
      <Footer />
      <ToastHost />
    </div>
  )
}
