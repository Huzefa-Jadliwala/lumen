import { cn } from '../../../lib/cn'
import type { Fact } from '../../../lib/types'
import { FactIdBadge } from '../shared/FactIdBadge'
import { ROLE, roleOfFact } from '../shared/roles'

type Props = { id: string; fact?: Fact; company?: string; onShow?: () => void }

/** A fact id on an idea card. Hover shows the fact, quote and page; a click shows it in the PDF. */
export function FactChip({ id, fact, company, onShow }: Props) {
  const role = ROLE[roleOfFact(id)]
  return (
    <span className="group/chip relative inline-flex">
      <FactIdBadge
        factId={id}
        // A span, not a button: the chip sits inside the clickable idea card.
        role={onShow ? 'button' : undefined}
        tabIndex={onShow ? 0 : undefined}
        onClick={(e) => {
          if (!onShow) return
          e.stopPropagation() // show the source, do not pick the idea
          onShow()
        }}
        onKeyDown={(e) => {
          if (onShow && (e.key === 'Enter' || e.key === ' ')) {
            e.preventDefault()
            e.stopPropagation()
            onShow()
          }
        }}
        className={onShow && 'cursor-pointer hover:ring-1 hover:ring-current'}
      />
      {fact && (
        <span
          role="tooltip"
          className="pointer-events-none invisible absolute bottom-full left-0 z-30 mb-2 w-80 rounded-lg border border-line bg-panel p-3 text-left text-xs opacity-0 shadow-xl transition group-hover/chip:visible group-hover/chip:opacity-100"
        >
          <span className={cn('block font-mono text-[10px] tracking-wider uppercase', role.text)}>
            {id} · {company ?? role.label} · page {fact.page}
          </span>
          <span className="mt-1 block font-semibold text-ink">{fact.statement}</span>
          <span className="mt-1.5 block border-l-2 border-line pl-2 text-muted italic">“{fact.quote}”</span>
          {onShow && <span className="mt-2 block text-[11px] text-brand">Click to show it in the PDF</span>}
        </span>
      )}
    </span>
  )
}
