import type { ReactNode } from 'react'
import { cn } from '../../lib/cn'

type Option<T extends string> = { value: T; label: string; icon?: ReactNode }

type Props<T extends string> = { label: string; value: T; options: Option<T>[]; onChange: (value: T) => void }

/** A row of options where exactly one is chosen (a radio group that looks like tabs). */
export function SegmentedControl<T extends string>({ label, value, options, onChange }: Props<T>) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex rounded-md border border-line bg-hover p-0.5">
      {options.map((o) => (
        <button
          key={o.value}
          role="radio"
          aria-checked={value === o.value}
          onClick={() => onChange(o.value)}
          className={cn(
            'flex items-center gap-1.5 rounded px-2.5 py-1 text-xs font-medium transition',
            value === o.value ? 'bg-panel text-ink shadow-sm' : 'text-muted hover:text-ink',
          )}
        >
          {o.icon}
          {o.label}
        </button>
      ))}
    </div>
  )
}
