import type { HTMLAttributes } from 'react'
import { cn } from '../../../lib/cn'
import { ROLE, roleOfFact } from './roles'

type Props = HTMLAttributes<HTMLSpanElement> & { factId: string }

/** A fact id (S3, R5) in its company's colour. The one look for fact ids on every screen; extra props pass through. */
export function FactIdBadge({ factId, className, ...rest }: Props) {
  return (
    <span {...rest} className={cn('rounded px-1.5 py-0.5 font-mono text-[11px] font-semibold', ROLE[roleOfFact(factId)].soft, className)}>
      {factId}
    </span>
  )
}
