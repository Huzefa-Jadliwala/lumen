import { CheckCircle2, ChevronLeft, ChevronRight, Lightbulb, Sparkles } from 'lucide-react'
import { useState } from 'react'
import { Button } from '../../../components/ui/Button'
import { cn } from '../../../lib/cn'
import { staggerStyle } from '../../../lib/stagger'
import type { ArticleIdea } from '../../../lib/types'
import type { FactIndex } from '../shared/factIndex'
import { FactChip } from './FactChip'

/** Ideas are shown 4 at a time (2×2), so the page never grows; older sets stay reachable with ‹ ›. */
const PER_PAGE = 4

type Props = {
  ideas: ArticleIdea[]
  /** Every fact of both PDFs by id, for the hover card on each fact chip. */
  facts: FactIndex
  /** The angle typed now; the idea with this title is marked as chosen. */
  selected: string
  /** Show a fact in step 2 (Review facts), with its quote highlighted in the PDF (click on a fact chip). */
  onShowFact: (factId: string) => void
  onPick: (title: string) => void
  onMore: () => Promise<void>
  loadingMore: boolean
  disabled?: boolean
}

/** Angles the two PDFs support. Picking one fills the angle; "More ideas" shows a new set. */
export function IdeasPanel({ ideas, facts, selected, onShowFact, onPick, onMore, loadingMore, disabled = false }: Props) {
  const pages = Math.max(1, Math.ceil(ideas.length / PER_PAGE))
  // null = follow the newest set (also right after "More ideas"); a number = the set the user went back to.
  const [chosenPage, setChosenPage] = useState<number | null>(null)
  const page = Math.min(chosenPage ?? pages - 1, pages - 1)
  const shown = ideas.slice(page * PER_PAGE, page * PER_PAGE + PER_PAGE)

  const more = async () => {
    await onMore()
    setChosenPage(null) // jump to the new set
  }

  return (
    <div>
      <div className="mb-3 flex items-center gap-2">
        <Lightbulb size={16} className="text-brand" />
        <h3 className="flex-1 text-sm font-semibold">Ideas from these PDFs</h3>
        {pages > 1 && (
          <div className="flex items-center gap-1 font-mono text-[11px] text-muted">
            <button
              onClick={() => setChosenPage(page - 1)}
              disabled={page === 0}
              className="rounded p-1 hover:bg-hover hover:text-ink disabled:opacity-30"
              aria-label="Earlier ideas"
            >
              <ChevronLeft size={14} />
            </button>
            {page + 1} / {pages}
            <button
              onClick={() => setChosenPage(page + 1)}
              disabled={page === pages - 1}
              className="rounded p-1 hover:bg-hover hover:text-ink disabled:opacity-30"
              aria-label="Newer ideas"
            >
              <ChevronRight size={14} />
            </button>
          </div>
        )}
        <Button variant="ghost" size="sm" icon={<Sparkles size={14} />} onClick={more} loading={loadingMore} disabled={disabled}>
          {ideas.length === 0 ? 'Get ideas' : 'More ideas'}
        </Button>
      </div>

      {loadingMore ? (
        // Placeholder cards of about the height of an idea card, so the layout does not jump.
        <div className="grid gap-2 sm:grid-cols-2" aria-label="Finding more ideas">
          {Array.from({ length: PER_PAGE }, (_, i) => (
            <div key={i} className="h-[118px] animate-pulse rounded-lg border border-line bg-hover/60" />
          ))}
        </div>
      ) : ideas.length === 0 ? (
        <p className="rounded-lg border border-dashed border-line p-4 text-sm text-muted">
          No ideas yet. Click <b>Get ideas</b>, or type your own angle below.
        </p>
      ) : (
        <div className="grid gap-2 sm:grid-cols-2">
          {shown.map((idea, i) => {
            const active = idea.title === selected
            return (
              <button
                key={idea.id}
                onClick={() => onPick(idea.title)}
                disabled={disabled}
                aria-pressed={active}
                style={staggerStyle(i)}
                className={cn(
                  'animate-rise relative flex flex-col rounded-lg border p-3 text-left transition disabled:opacity-60',
                  active ? 'border-brand bg-brand-soft shadow-sm' : 'border-line bg-panel hover:border-brand/50 hover:bg-hover',
                )}
              >
                {active && <CheckCircle2 size={16} className="absolute top-2.5 right-2.5 text-brand" aria-label="Chosen" />}
                <span className="line-clamp-2 pr-5 text-sm font-semibold" title={idea.title}>
                  {idea.title}
                </span>
                <span className="mt-1 line-clamp-2 text-xs text-muted" title={idea.why}>
                  {idea.why}
                </span>
                <span className="mt-auto flex flex-wrap gap-1 pt-2">
                  {idea.fact_ids.map((id) => {
                    const known = facts.get(id)
                    return (
                      <FactChip
                        key={id}
                        id={id}
                        fact={known?.fact}
                        company={known?.company}
                        onShow={known ? () => onShowFact(id) : undefined}
                      />
                    )
                  })}
                </span>
              </button>
            )
          })}
        </div>
      )}
    </div>
  )
}
