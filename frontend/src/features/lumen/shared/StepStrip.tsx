import { Check } from 'lucide-react'
import { Link } from 'react-router'
import { cn } from '../../../lib/cn'
import { STEP_LABELS, type Step } from './steps'

type Props = {
  current: Step
  /** Where a step leads, for the steps the user can go to from here (other steps are plain text). */
  links?: Partial<Record<Step, string>>
}

/** Where the user is in Lumen: done steps get a tick, the current one is highlighted, reachable ones are links. */
export function StepStrip({ current, links = {} }: Props) {
  return (
    <ol className="flex flex-wrap items-center justify-center gap-x-2.5 gap-y-2 text-sm">
      {STEP_LABELS.map((label, i) => {
        const done = i < current
        const link = i !== current ? links[i as Step] : undefined
        const body = (
          <>
            <span
              className={cn(
                'grid h-6 w-6 shrink-0 place-items-center rounded-full font-mono text-xs',
                i === current && 'bg-brand text-white',
                done && 'bg-brand-soft text-brand',
                i > current && 'border border-line',
              )}
            >
              {done ? <Check size={13} strokeWidth={3} /> : i + 1}
            </span>
            {label}
          </>
        )
        return (
          <li key={label} className="flex items-center gap-2.5" aria-current={i === current ? 'step' : undefined}>
            {i > 0 && <span className={cn('hidden h-px w-6 sm:block', i <= current ? 'bg-brand/50' : 'bg-line')} aria-hidden />}
            {link ? (
              <Link to={link} className="flex items-center gap-2 rounded-md text-muted transition hover:text-brand">
                {body}
              </Link>
            ) : (
              <span className={cn('flex items-center gap-2', i === current ? 'font-medium text-ink' : 'text-muted')}>{body}</span>
            )}
          </li>
        )
      })}
    </ol>
  )
}
