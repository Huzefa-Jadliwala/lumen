import { FileText } from 'lucide-react'
import { formatTime, plural } from '../../../lib/format'
import type { ContextSummary } from '../../../lib/types'

type Props = { contexts: ContextSummary[]; onSelect: (contextId: string) => void }

/** Every PDF pair read before, as a compact list (the "Show all" dialog). Picking one skips the upload and the reading. */
export function SavedPairList({ contexts, onSelect }: Props) {
  return (
    <ul className="divide-y divide-line overflow-hidden rounded-lg border border-line">
      {contexts.map((c) => (
        <li key={c.context_id}>
          <button onClick={() => onSelect(c.context_id)} className="flex w-full items-center gap-3 px-3 py-2.5 text-left transition hover:bg-hover">
            <FileText size={16} className="shrink-0 text-muted" />
            <span className="min-w-0 flex-1">
              <span className="block truncate text-sm font-medium">
                {c.sender.company} → {c.receiver.company}
              </span>
              <span className="block truncate font-mono text-[11px] text-muted">
                {c.sender.filename} · {c.receiver.filename} · {c.sender.facts} + {c.receiver.facts} facts
              </span>
            </span>
            <span className="shrink-0 text-right font-mono text-[11px] text-muted">
              <span className="block">{plural(c.articles, 'article')}</span>
              <span className="block">{formatTime(c.created_at)}</span>
            </span>
          </button>
        </li>
      ))}
    </ul>
  )
}
