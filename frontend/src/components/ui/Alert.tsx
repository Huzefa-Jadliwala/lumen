import { CircleAlert, CircleCheck, Info, TriangleAlert } from 'lucide-react'
import type { ReactNode } from 'react'
import { cn } from '../../lib/cn'

type Tone = 'info' | 'ok' | 'warn' | 'bad'

const STYLES: Record<Tone, { box: string; icon: ReactNode }> = {
  info: { box: 'border-line bg-hover text-ink', icon: <Info size={16} className="text-muted" /> },
  ok: { box: 'border-ok/30 bg-ok/10 text-ink', icon: <CircleCheck size={16} className="text-ok" /> },
  warn: { box: 'border-warn/40 bg-warn/10 text-ink', icon: <TriangleAlert size={16} className="text-warn" /> },
  bad: { box: 'border-bad/30 bg-bad/10 text-ink', icon: <CircleAlert size={16} className="text-bad" /> },
}

/** A message box with an icon: info, ok, warn or bad (bad is announced as an alert to screen readers). */
export function Alert({ tone = 'info', children }: { tone?: Tone; children: ReactNode }) {
  const style = STYLES[tone]
  return (
    <div role={tone === 'bad' ? 'alert' : 'status'} className={cn('flex gap-2 rounded-lg border px-4 py-3 text-sm', style.box)}>
      <span className="mt-0.5 shrink-0">{style.icon}</span>
      <div className="min-w-0">{children}</div>
    </div>
  )
}
