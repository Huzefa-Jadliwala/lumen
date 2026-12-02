import { useEffect, useState } from 'react'

/** Seconds since mount; shown next to slow AI steps so the user sees progress. */
export function ElapsedTimer() {
  const [seconds, setSeconds] = useState(0)
  useEffect(() => {
    const id = setInterval(() => setSeconds((s) => s + 1), 1000)
    return () => clearInterval(id)
  }, [])
  return <span className="font-mono text-xs text-muted">{seconds}s</span>
}
