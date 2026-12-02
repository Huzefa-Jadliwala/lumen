import { ArrowRight, FileText } from 'lucide-react'
import { CardButton, CardGrid } from '../../../components/ui/CardGrid'
import { api } from '../../../lib/api'
import { cn } from '../../../lib/cn'
import { formatTime, plural } from '../../../lib/format'
import type { ContextSummary, DocumentSummary } from '../../../lib/types'

type Props = { contexts: ContextSummary[]; onSelect: (contextId: string) => void; disabled?: boolean }

/** The newest saved PDF pairs as cards: one click back into a PDF pair, without reading the PDFs again. */
export function RecentPairs({ contexts, onSelect, disabled }: Props) {
  return (
    <CardGrid items={contexts} itemKey={(c) => c.context_id}>
      {(c) => (
        <CardButton onClick={() => onSelect(c.context_id)} disabled={disabled} className="items-center gap-3 disabled:opacity-50">
          <span className="relative h-14 w-16 shrink-0">
            <Thumb doc={c.sender} className="left-0 top-0 -rotate-6" />
            <Thumb doc={c.receiver} className="right-0 bottom-0 rotate-6" />
          </span>
          <span className="min-w-0 flex-1">
            <span className="block truncate text-sm font-semibold">
              {c.sender.company} → {c.receiver.company}
            </span>
            <span className="block truncate font-mono text-[11px] text-muted">
              {c.sender.facts} + {c.receiver.facts} facts · {plural(c.articles, 'article')}
            </span>
            <span className="block font-mono text-[11px] text-muted">{formatTime(c.created_at)}</span>
          </span>
          <ArrowRight size={16} className="shrink-0 text-muted transition group-hover:translate-x-0.5 group-hover:text-brand" />
        </CardButton>
      )}
    </CardGrid>
  )
}

/** Page 1 of one PDF, tilted, as in a small stack of two; a file icon when the PDF was not kept. */
function Thumb({ doc, className }: { doc: DocumentSummary; className: string }) {
  return (
    <span className={cn('absolute grid h-12 w-9 place-items-center overflow-hidden rounded-sm border border-line bg-white shadow-sm', className)}>
      {doc.has_file ? (
        <img src={api.documents.thumbnailUrl(doc.document_id)} alt="" className="h-full w-full object-cover object-top" />
      ) : (
        <FileText size={14} className="text-muted" />
      )}
    </span>
  )
}
