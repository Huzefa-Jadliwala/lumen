import { ExternalLink, FileText } from 'lucide-react'
import type { ReactNode } from 'react'
import { PdfView } from '../../../components/pdf/PdfView'
import { SegmentedControl } from '../../../components/ui/SegmentedControl'
import { api } from '../../../lib/api'
import { plural } from '../../../lib/format'
import type { DocumentSummary, FactSheet } from '../../../lib/types'
import { ROLES, type Role } from '../shared/roles'
import { FactRow } from './FactRow'

/** What step 2 shows: one company's PDF at a page, and the fact in focus. `key` changes on every click. */
export type SourceFocus = { role: Role; page: number; factId?: string; key: number }

type Props = {
  docs: Record<Role, { doc: DocumentSummary; facts: FactSheet }>
  focus: SourceFocus
  onFocus: (focus: Omit<SourceFocus, 'key'>) => void
  /** Shown at the right of the top row, e.g. the button to the next step. */
  action?: ReactNode
}

/** The PDF on the left, its facts on the right: ⓘ → "Show in PDF" highlights the quote in the PDF. */
export function SourcesPanel({ docs, focus, onFocus, action }: Props) {
  const { doc, facts } = docs[focus.role]
  const ocrPages = new Set(doc.ocr_page_numbers)
  const quote = facts.facts.find((f) => f.id === focus.factId)?.quote

  return (
    <div className="flex h-full min-h-0 flex-col gap-3">
      <div className="grid items-center gap-3 md:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)]">
        <div className="flex min-w-0 items-center gap-2 font-mono text-xs text-muted">
          <span className="truncate" title={doc.filename}>
            {doc.filename} · {plural(doc.pages, 'page')}
          </span>
          {doc.has_file && (
            <a
              href={api.documents.fileUrl(doc.document_id)}
              target="_blank"
              rel="noreferrer"
              title="Open the PDF in a new tab"
              className="flex shrink-0 items-center gap-1 rounded-md px-1.5 py-1 font-sans transition hover:bg-hover hover:text-ink"
            >
              <ExternalLink size={13} /> New tab
            </a>
          )}
        </div>
        <SegmentedControl
          label="Document"
          value={focus.role}
          options={ROLES.map((r) => ({
            value: r,
            label: `${docs[r].doc.company} · ${docs[r].facts.facts.length} facts`,
          }))}
          onChange={(role) => onFocus({ role, page: 1 })}
        />
        <div className="md:justify-self-end">{action}</div>
      </div>

      <div className="grid min-h-0 flex-1 gap-4 lg:grid-cols-[minmax(0,1.35fr)_minmax(0,1fr)]">
        <section className="min-h-[360px]">
          {doc.has_file ? (
            <PdfView
              key={doc.document_id} // another document: fresh viewer
              url={api.documents.fileUrl(doc.document_id)}
              target={{ page: focus.page, quote, key: focus.key }}
            />
          ) : (
            <div className="grid h-full place-items-center rounded-lg border border-dashed border-line p-6 text-center text-sm text-muted">
              <span>
                <FileText className="mx-auto mb-2" />
                The original PDF was not kept for this upload (it was read before files were stored).
              </span>
            </div>
          )}
        </section>

        <section className="flex min-h-0 flex-col">
          <h3 className="mb-1.5 px-1 text-xs font-semibold tracking-wider text-muted uppercase">Facts ({facts.facts.length})</h3>
          {facts.facts.length === 0 ? (
            <p className="px-1 text-sm text-muted">No facts were found in this document.</p>
          ) : (
            <ol className="relative min-h-0 flex-1 space-y-0.5 overflow-y-auto pr-1">
              {facts.facts.map((f) => (
                <FactRow
                  key={f.id}
                  fact={f}
                  ocr={ocrPages.has(f.page)}
                  focused={f.id === focus.factId}
                  onShowInPdf={() => onFocus({ role: focus.role, page: f.page, factId: f.id })}
                />
              ))}
            </ol>
          )}
        </section>
      </div>
    </div>
  )
}
