import { useId, type InputHTMLAttributes } from 'react'
import { cn } from '../../lib/cn'

type Props = InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string; error?: string }

/** A labelled text input with an optional hint below it; an error replaces the hint and marks the field red. */
export function TextField({ label, hint, error, className, ...input }: Props) {
  const id = useId()
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-1 block text-sm font-medium">
        {label}
      </label>
      <input
        id={id}
        {...input}
        aria-invalid={!!error}
        aria-describedby={hint || error ? `${id}-hint` : undefined}
        className={cn(
          'block h-10 w-full rounded-md border bg-panel px-3 text-sm outline-none transition placeholder:text-muted focus:ring-2 focus:ring-brand/25 disabled:opacity-60',
          error ? 'border-bad' : 'border-line focus:border-brand',
        )}
      />
      {(error || hint) && (
        <p id={`${id}-hint`} className={cn('mt-1 text-xs', error ? 'text-bad' : 'text-muted')}>
          {error ?? hint}
        </p>
      )}
    </div>
  )
}
