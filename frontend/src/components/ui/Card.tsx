import type { ReactNode } from 'react'
import { cn } from '../../lib/cn'

/** A rounded panel with a border: the base box of most screens. */
export function Card({ className, children }: { className?: string; children: ReactNode }) {
  return <section className={cn('rounded-xl border border-line bg-panel', className)}>{children}</section>
}
