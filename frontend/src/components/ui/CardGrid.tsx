import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { cn } from '../../lib/cn'
import { staggerStyle } from '../../lib/stagger'

type GridProps<T> = { items: T[]; itemKey: (item: T) => string; children: (item: T) => ReactNode }

/** Up to three cards per row; the cards rise in one after the other. */
export function CardGrid<T>({ items, itemKey, children }: GridProps<T>) {
  return (
    <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      {items.map((item, i) => (
        <li key={itemKey(item)} className="animate-rise" style={staggerStyle(i)}>
          {children(item)}
        </li>
      ))}
    </ul>
  )
}

/** A whole card as one button: lifts and gets a brand border on hover. `group` lets children react to that hover. */
export function CardButton({ className, ...rest }: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      {...rest}
      className={cn(
        'group flex w-full rounded-xl border border-line bg-panel p-3 text-left transition hover:-translate-y-0.5 hover:border-brand/60 hover:shadow-md',
        className,
      )}
    />
  )
}
