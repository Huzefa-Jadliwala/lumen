import { cn } from '../../../lib/cn'
import type { ArticleResponse, Verdict } from '../../../lib/types'
import type { FieldKey, Segment } from './sentences'

/** How a checked sentence is marked: backed by facts, needs review, or general wording (no mark until hovered). */
const MARK: Record<Verdict, string> = {
  supported: 'underline decoration-ok/70 decoration-2 underline-offset-[5px]',
  unsupported: 'bg-warn/15 underline decoration-warn decoration-wavy decoration-2 underline-offset-[5px]',
  no_factual_claim: '',
}

type Props = {
  data: ArticleResponse
  fields: Map<FieldKey, Segment[]>
  selected: number | null
  onSelect: (check: number) => void
}

/** The article as a reader sees it, with every checked sentence marked by its verdict. Click one for its evidence. */
export function ArticlePreview({ data, fields, selected, onSelect }: Props) {
  const render = (key: FieldKey) =>
    (fields.get(key) ?? []).map((s, i) => {
      if (s.check === undefined) return <span key={i}>{s.text}</span>
      const check = data.report.fact_checks[s.check]
      return (
        <span
          key={i}
          role="button"
          tabIndex={0}
          onClick={() => onSelect(s.check!)}
          onKeyDown={(e) => {
            if (e.key !== 'Enter' && e.key !== ' ') return
            e.preventDefault()
            onSelect(s.check!)
          }}
          title={check.verdict === 'no_factual_claim' ? 'General wording, no fact needed' : 'Show the evidence'}
          className={cn(
            'cursor-pointer rounded-sm box-decoration-clone transition hover:bg-hover',
            MARK[check.verdict],
            selected === s.check && 'bg-brand-soft ring-2 ring-brand/60',
          )}
        >
          {s.text}
        </span>
      )
    })

  const body = data.article.body.map((_, i) => `body_${i + 1}` as FieldKey)
  return (
    <article className="mx-auto max-w-2xl px-6 py-8">
      <h1 className="mb-4 text-3xl leading-tight font-bold">{render('headline')}</h1>
      <p className="mb-6 text-lg leading-relaxed text-muted">{render('lead')}</p>
      {body.map((key) => (
        <p key={key} className="mb-4 leading-relaxed">
          {render(key)}
        </p>
      ))}
      <p className="mt-6 rounded-lg border-2 border-brand bg-brand-soft px-5 py-4 font-semibold">{render('call_to_action')}</p>
    </article>
  )
}
