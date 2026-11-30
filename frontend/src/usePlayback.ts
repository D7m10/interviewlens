import { useCallback, useEffect, useRef, useState } from 'react'

export interface Playback {
  time: number
  playing: boolean
  duration: number
  virtual: boolean
  videoRef: React.RefObject<HTMLVideoElement | null>
  seek: (t: number, play?: boolean) => void
  toggle: () => void
}

/** Shared clock for the report: a real <video>/<audio> element, or a virtual clock when there is no media. */
export function usePlayback(mediaUrl: string | null, reportDuration: number): Playback {
  const videoRef = useRef<HTMLVideoElement | null>(null)
  const [time, setTime] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [mediaDuration, setMediaDuration] = useState<number | null>(null)
  const virtual = !mediaUrl
  const vt = useRef({ t: 0, last: 0 })
  const duration = mediaDuration || reportDuration

  // rAF loop keeps the transcript highlight smooth while playing
  useEffect(() => {
    if (!playing) return
    let raf = 0
    vt.current.last = performance.now()
    const tick = (now: number) => {
      if (virtual) {
        vt.current.t = Math.min(duration, vt.current.t + (now - vt.current.last) / 1000)
        vt.current.last = now
        setTime(vt.current.t)
        if (vt.current.t >= duration) setPlaying(false)
      } else if (videoRef.current) {
        setTime(videoRef.current.currentTime)
      }
      raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [playing, virtual, duration])

  useEffect(() => {
    const v = videoRef.current
    if (!v || virtual) return
    const onPlay = () => setPlaying(true)
    const onPause = () => { setPlaying(false); setTime(v.currentTime) }
    const onSeeked = () => setTime(v.currentTime)
    const onMeta = () => isFinite(v.duration) && setMediaDuration(v.duration)
    v.addEventListener('play', onPlay)
    v.addEventListener('pause', onPause)
    v.addEventListener('ended', onPause)
    v.addEventListener('seeked', onSeeked)
    v.addEventListener('timeupdate', onSeeked)
    v.addEventListener('loadedmetadata', onMeta)
    return () => {
      v.removeEventListener('play', onPlay)
      v.removeEventListener('pause', onPause)
      v.removeEventListener('ended', onPause)
      v.removeEventListener('seeked', onSeeked)
      v.removeEventListener('timeupdate', onSeeked)
      v.removeEventListener('loadedmetadata', onMeta)
    }
  }, [virtual, mediaUrl])

  const seek = useCallback((t: number, play = true) => {
    const clamped = Math.max(0, Math.min(t, duration || t))
    if (virtual) {
      vt.current.t = clamped
      setTime(clamped)
      if (play) setPlaying(true)
      return
    }
    const v = videoRef.current
    if (!v) return
    v.currentTime = clamped
    setTime(clamped)
    if (play) v.play().catch(() => { /* autoplay blocked */ })
  }, [virtual, duration])

  const toggle = useCallback(() => {
    if (virtual) { setPlaying((p) => !p); return }
    const v = videoRef.current
    if (!v) return
    if (v.paused) v.play().catch(() => {})
    else v.pause()
  }, [virtual])

  return { time, playing, duration, virtual, videoRef, seek, toggle }
}
