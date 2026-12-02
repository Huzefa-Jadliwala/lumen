import type { ReactNode } from 'react'
import { cn } from '../../lib/cn'

export type BadgeTone = 'neutral' | 'brand' | 'ok' | 'warn' | 'bad'

const TONES: Record<BadgeTone, string> = {
  neutral: 'bg-hover text-muted',
  brand: 'bg-brand-soft text-brand',
  ok: 'bg-ok/15 text-ok',
  warn: 'bg-warn/15 text-warn',
  bad: 'bg-bad/15 text-bad',
}

/** A small coloured label, e.g. a verdict or a file name (`mono`). */
export function Badge({ tone = 'neutral', mono = false, children }: { tone?: BadgeTone; mono?: boolean; children: ReactNode }) {
  return (
    <span className={cn('inline-flex items-center rounded px-1.5 py-0.5 text-[11px] font-semibold', mono && 'font-mono', TONES[tone])}>
      {children}
    </span>
  )
}
