import { useState } from 'react'
import { cn } from '../../lib/cn'
import { DiagramCanvas } from './canvas/DiagramCanvas'
import { DIAGRAMS } from './diagrams'

/** How Lumen works, as zoomable diagrams: architecture, data model, the two flows and the cloud plan. */
export function ArchitecturePage() {
  const [index, setIndex] = useState(0)
  const diagram = DIAGRAMS[index]

  return (
    <div className="flex h-full flex-col gap-3">
      <div role="tablist" aria-label="Diagrams" className="flex shrink-0 gap-1 overflow-x-auto overflow-y-hidden border-b border-line">
        {DIAGRAMS.map((d, i) => (
          <button
            key={d.id}
            role="tab"
            aria-selected={i === index}
            onClick={() => setIndex(i)}
            className={cn(
              '-mb-px shrink-0 border-b-2 px-3 py-2 text-sm whitespace-nowrap transition',
              i === index ? 'border-brand font-semibold text-brand' : 'border-transparent text-muted hover:text-ink',
            )}
          >
            {d.label}
          </button>
        ))}
        <span className="ml-auto hidden shrink-0 self-center pr-1 text-xs text-muted md:block">scroll = zoom · drag = move · click a box</span>
      </div>
      {/* key: every diagram starts fresh (own nodes, fitted to the screen) */}
      <div role="tabpanel" className="min-h-[480px] flex-1 overflow-hidden rounded-xl border border-line bg-panel">
        <DiagramCanvas key={diagram.id} diagram={diagram} />
      </div>
    </div>
  )
}
