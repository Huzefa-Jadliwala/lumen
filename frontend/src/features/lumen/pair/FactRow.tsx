import { BadgeCheck, FileSearch, Info, ScanText } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { cn } from '../../../lib/cn'
import type { Fact } from '../../../lib/types'
import { FactIdBadge } from '../shared/FactIdBadge'

type Props = { fact: Fact; ocr: boolean; focused: boolean; onShowInPdf: () => void }

/**
 * One fact: the statement only, so the list stays short. ⓘ opens its proof: the exact quote, the page, that code
 * found the quote in the PDF, and whether the page was read by OCR. No confidence score: the model has no reliable one.
 */
export function FactRow({ fact, ocr, focused, onShowInPdf }: Props) {
  // null = follow the focus (a fact opened from "Show in PDF" or an idea chip); true/false = the user's own click.
  const [toggled, setToggled] = useState<boolean | null>(null)
  const open = toggled ?? focused
  const ref = useRef<HTMLLIElement>(null)

  useEffect(() => {
    // Scroll only the facts list, never the page (scrollIntoView would move every scrolling parent).
    const el = ref.current
    const list = el?.parentElement
    if (!focused || !el || !list) return
    const top = el.offsetTop
    if (top < list.scrollTop || top + el.offsetHeight > list.scrollTop + list.clientHeight) {
      list.scrollTo({ top: top - 8, behavior: 'smooth' })
    }
  }, [focused])

  return (
    <li ref={ref} className={cn('rounded-lg border px-3 py-2 transition', focused ? 'border-brand/60 bg-brand-soft' : 'border-transparent hover:bg-hover')}>
      <div className="flex items-start gap-2.5">
        <FactIdBadge factId={fact.id} className="mt-0.5 shrink-0" />
        <p className="min-w-0 flex-1 text-sm">{fact.statement}</p>
        <button
          onClick={() => setToggled(!open)}
          aria-expanded={open}
          title={open ? 'Hide the source' : 'Show the source'}
          aria-label={open ? 'Hide the source' : 'Show the source'}
          className={cn('shrink-0 rounded p-1 transition hover:bg-hover hover:text-ink', open ? 'text-brand' : 'text-muted')}
        >
          <Info size={15} />
        </button>
      </div>
      {open && (
        <div className="mt-2 ml-9 space-y-2 text-xs">
          <blockquote className="border-l-2 border-line pl-2 text-muted italic">“{fact.quote}”</blockquote>
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
            <span className="font-mono text-muted">page {fact.page}</span>
            <span className="flex items-center gap-1 text-ok" title="Code found this exact quote in the PDF text; facts without it were dropped">
              <BadgeCheck size={13} /> Quote found in the PDF
            </span>
            {ocr && (
              <span className="flex items-center gap-1 text-warn" title="This page had no text layer; it was read from the page image">
                <ScanText size={13} /> Read by OCR: worth a second look
              </span>
            )}
            <button onClick={onShowInPdf} className="ml-auto flex items-center gap-1 font-medium text-brand hover:underline">
              <FileSearch size={13} /> Show in PDF
            </button>
          </div>
        </div>
      )}
    </li>
  )
}
