import { useEffect, useState } from 'react'
import Header from './components/Header'
import Footer from './components/Footer'
import UploadPage from './pages/UploadPage'
import ReportPage from './pages/ReportPage'

// Minimal hash router: #/ (upload), #/report/<job_id>, #/demo
function useHashRoute() {
  const [hash, setHash] = useState(() => window.location.hash || '#/')
  useEffect(() => {
    const onChange = () => setHash(window.location.hash || '#/')
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return hash
}

export default function App() {
  const hash = useHashRoute()
  let page = <UploadPage />
  const m = hash.match(/^#\/report\/([a-f0-9]{32})/)
  if (hash.startsWith('#/demo')) page = <ReportPage key="demo" jobId="demo" />
  else if (m) page = <ReportPage key={m[1]} jobId={m[1]} />

  return (
    <div className="flex min-h-screen flex-col">
      <Header />
      <main className="mx-auto w-full max-w-[1500px] flex-1 px-4 py-6">{page}</main>
      <Footer />
    </div>
  )
}
