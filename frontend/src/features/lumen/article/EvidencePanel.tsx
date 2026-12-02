import { FileSearch, MousePointerClick } from 'lucide-react'
import { useState } from 'react'
import { Badge, type BadgeTone } from '../../../components/ui/Badge'
import { PdfView } from '../../../components/pdf/PdfView'
import { api } from '../../../lib/api'
import { cn } from '../../../lib/cn'
import type { ClaimCheck, ContextDetail, Verdict } from '../../../lib/types'
import { FactIdBadge } from '../shared/FactIdBadge'
import { roleOfFact } from '../shared/roles'

const VERDICT: Record<Verdict, { label: string; tone: BadgeTone }> = {
  supported: { label: 'Backed by facts', tone: 'ok' },
  unsupported: { label: 'Not backed: needs review', tone: 'warn' },
  no_factual_claim: { label: 'General wording', tone: 'neutral' },
}

type Props = { check: ClaimCheck | null; detail: ContextDetail | null }

/**
 * The proof for one sentence: the checker's verdict and reason, the facts it cites with their quotes, and the
 * source PDF with the quote highlighted. The PDF viewer stays loaded between sentences; only the highlight moves.
 */
export function EvidencePanel({ check, detail }: Props) {
  // Which of the cited facts is shown in the PDF, and a key that changes on every click (highlight again).
  const [chosen, setChosen] = useState(0)
  const [key, setKey] = useState(0)
  // Another sentence: start at its first fact and highlight again (React's "adjust state when a prop changes").
  const [seen, setSeen] = useState(check)
  if (check !== seen) {
    setSeen(check)
    setChosen(0)
    setKey((k) => k + 1)
  }

  if (!check) {
    return (
      <div className="grid h-full place-items-center rounded-xl border border-dashed border-line p-6 text-center text-sm text-muted">
        <span>
          <MousePointerClick className="mx-auto mb-2" />
          Click a sentence in the article to see the facts behind it and the quote in the PDF.
          <br />
          <span className="mt-2 inline-block">
            <span className="underline decoration-ok decoration-2 underline-offset-4">Backed</span> ·{' '}
            <span className="bg-warn/15 underline decoration-warn decoration-wavy decoration-2 underline-offset-4">needs review</span> · no
            mark = general wording
          </span>
        </span>
      </div>
    )
  }

  const facts = check.evidence_fact_ids.map((id) => {
    const role = roleOfFact(id)
    const sheet = role === 'sender' ? detail?.sender_facts : detail?.receiver_facts
    return { id, fact: sheet?.facts.find((f) => f.id === id), doc: role === 'sender' ? detail?.sender : detail?.receiver }
  })
  const shown = facts[Math.min(chosen, facts.length - 1)]

  return (
    <div className="flex h-full min-h-0 flex-col gap-3 rounded-xl border border-line bg-panel p-4">
      <div>
        <Badge tone={VERDICT[check.verdict].tone}>{VERDICT[check.verdict].label}</Badge>
        <p className="mt-2 text-sm font-medium">“{check.sentence}”</p>
        {check.reason && <p className="mt-1 text-xs text-muted">Checker: {check.reason}</p>}
      </div>

      {facts.length > 0 && (
        <ul className="max-h-40 space-y-1 overflow-y-auto">
          {facts.map((f, i) => (
            <li key={f.id}>
              <button
                onClick={() => {
                  setChosen(i)
                  setKey((k) => k + 1)
                }}
                className={cn(
                  'flex w-full items-start gap-2 rounded-lg border px-2 py-1.5 text-left text-xs transition',
                  f === shown ? 'border-brand/60 bg-brand-soft' : 'border-transparent hover:bg-hover',
                )}
              >
                <FactIdBadge factId={f.id} className="shrink-0" />
                <span className="min-w-0 flex-1">
                  {f.fact ? (
                    <>
                      <span className="block text-ink">{f.fact.statement}</span>
                      <span className="block text-muted italic">“{f.fact.quote}” · page {f.fact.page}</span>
                    </>
                  ) : (
                    <span className="text-muted">This fact is not in the saved PDFs any more.</span>
                  )}
                </span>
                {f.fact && <FileSearch size={14} className="mt-0.5 shrink-0 text-brand" aria-label="Show in PDF" />}
              </button>
            </li>
          ))}
        </ul>
      )}

      <div className="min-h-[260px] flex-1">
        {shown?.fact && shown.doc?.has_file ? (
          <PdfView
            key={shown.doc.document_id}
            url={api.documents.fileUrl(shown.doc.document_id)}
            target={{ page: shown.fact.page, quote: shown.fact.quote, key }}
          />
        ) : (
          <p className="grid h-full place-items-center rounded-lg border border-dashed border-line p-4 text-center text-xs text-muted">
            {check.verdict === 'no_factual_claim'
              ? 'This sentence states no fact, so there is nothing to show in the PDFs.'
              : facts.length === 0
                ? 'The checker cited no fact for this sentence.'
                : 'The source PDF is not available for this fact.'}
          </p>
        )}
      </div>
    </div>
  )
}
