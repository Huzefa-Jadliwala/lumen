import type { PDFDocumentProxy } from 'pdfjs-dist'
import { Info, Loader2 } from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { loadPdfjs } from '../../lib/pdfjs'
import { findQuote, type Box, type TextRun } from './findQuote'
import { PdfPage } from './PdfPage'

/** Space around the pages: the p-3 padding of the scroll box, on both sides (12 px each). */
const PADDING_PX = 12
/** Page width is rounded down to this step, so small layout shifts do not redraw every page. */
const WIDTH_STEP_PX = 10
/** Lines of text left visible above a highlighted quote after scrolling to it. */
const ABOVE_QUOTE_PX = 80

/** What to show: a page, and optionally the quote to highlight on it. `key` changes on every click. */
export type PdfTarget = { page: number; quote?: string; key: number }

type Props = { url: string; target: PdfTarget }

/**
 * The PDF rendered with pdf.js, page under page, fitted to the width. "Show in PDF" highlights the fact's quote and
 * scrolls to it. When the quote is not in the page's text (a scanned page read by OCR), it says so and shows the page.
 */
export function PdfView({ url, target }: Props) {
  const scrollRef = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState(0)
  const [pdf, setPdf] = useState<PDFDocumentProxy | null>(null)
  const [failed, setFailed] = useState(false)
  // The text of every rendered page, in on-screen pixels (filled as pages finish drawing).
  const [texts, setTexts] = useState<ReadonlyMap<number, TextRun[]>>(new Map())

  // Fit the pages to the panel width.
  useEffect(() => {
    const el = scrollRef.current
    if (!el) return
    const observer = new ResizeObserver(([entry]) =>
      setWidth(Math.floor((entry.contentRect.width - 2 * PADDING_PX) / WIDTH_STEP_PX) * WIDTH_STEP_PX),
    )
    observer.observe(el)
    return () => observer.disconnect()
  }, [])

  useEffect(() => {
    let cancelled = false
    let destroy: (() => Promise<void>) | null = null
    loadPdfjs()
      .then((pdfjs) => {
        const task = pdfjs.getDocument({ url })
        destroy = () => task.destroy()
        return task.promise
      })
      .then((loaded) => !cancelled && setPdf(loaded))
      .catch(() => !cancelled && setFailed(true))
    return () => {
      cancelled = true
      void destroy?.()
    }
  }, [url])

  const onText = useCallback((number: number, runs: TextRun[]) => setTexts((m) => new Map(m).set(number, runs)), [])

  const found = useMemo(() => (pdf ? locate(target, texts, pdf.numPages) : null), [pdf, target, texts])

  // Scroll to the quote (or the page) once it is located. Scrolling is the only side effect here.
  const scrolledFor = useRef(-1)
  useEffect(() => {
    if (!found || found.status === 'waiting' || scrolledFor.current === target.key) return
    scrolledFor.current = target.key
    const page = found.status === 'found' ? found.page : target.page
    const offset = found.status === 'found' ? Math.min(...found.boxes.map((b) => b.top)) - ABOVE_QUOTE_PX : 0
    const el = scrollRef.current?.querySelector<HTMLElement>(`[data-page="${page}"]`)
    if (el && scrollRef.current) scrollRef.current.scrollTo({ top: el.offsetTop + offset - PADDING_PX, behavior: 'smooth' })
  }, [found, target])

  return (
    <div className="relative h-full overflow-hidden rounded-lg border border-line bg-hover">
      {found?.status === 'missing' && (
        <p className="absolute top-2 left-1/2 z-10 flex w-max max-w-[90%] -translate-x-1/2 items-center gap-1.5 rounded-full bg-panel px-3 py-1 text-xs shadow-md">
          <Info size={13} className="text-warn" /> The quote cannot be marked here (a scanned page has no text layer). It is on page{' '}
          {target.page}.
        </p>
      )}
      <div ref={scrollRef} className="relative h-full space-y-3 overflow-y-auto p-3">
        {failed && <p className="p-4 text-sm text-bad">The PDF could not be shown.</p>}
        {!pdf && !failed && <Loader2 className="mx-auto mt-10 animate-spin text-muted" aria-label="Loading PDF" />}
        {pdf &&
          width > 0 &&
          Array.from({ length: pdf.numPages }, (_, i) => i + 1).map((n) => (
            <PdfPage
              key={n}
              pdf={pdf}
              number={n}
              width={width}
              boxes={found?.status === 'found' && found.page === n ? found.boxes : []}
              onText={onText}
            />
          ))}
      </div>
    </div>
  )
}

/** The result of looking for the quote: found (where), missing (not in any page's text), still waiting for pages to render, or no quote asked (just the page). */
type Located = { status: 'found'; page: number; boxes: Box[] } | { status: 'missing' } | { status: 'waiting' } | { status: 'page' }

/** Where the target's quote is: on its own page first, then on any other page. */
function locate(target: PdfTarget, texts: ReadonlyMap<number, TextRun[]>, pageCount: number): Located {
  if (!target.quote) return texts.has(target.page) ? { status: 'page' } : { status: 'waiting' }
  const order = [target.page, ...Array.from({ length: pageCount }, (_, i) => i + 1).filter((n) => n !== target.page)]
  for (const n of order) {
    const runs = texts.get(n)
    if (!runs) continue
    const boxes = findQuote(runs, target.quote)
    if (boxes) return { status: 'found', page: n, boxes }
  }
  return order.every((n) => texts.has(n)) ? { status: 'missing' } : { status: 'waiting' }
}
