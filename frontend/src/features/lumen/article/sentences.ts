// Places the fact checker's sentences in the article text, so each sentence can be marked and clicked.
// The checker returns the sentence text (and a field name); the text decides where it is, the field name is only
// a hint, because models sometimes write "body" for "body_2".
import type { Article, ClaimCheck } from '../../../lib/types'

/** The article's parts in template order, keyed like the checker's `field`. */
export type FieldKey = 'headline' | 'lead' | 'body_1' | 'body_2' | 'body_3' | 'call_to_action'

/** A piece of one field: plain text, or a checked sentence (index into report.fact_checks). */
export type Segment = { text: string; check?: number }

function articleFields(article: Article): [FieldKey, string][] {
  return [
    ['headline', article.headline],
    ['lead', article.lead],
    ...article.body.map((p, i) => [`body_${i + 1}` as FieldKey, p] as [FieldKey, string]),
    ['call_to_action', article.call_to_action],
  ]
}

/**
 * Every field split into segments. `unplaced` lists checks whose sentence is not found in the text; they are shown
 * separately so a problem can never disappear just because it could not be marked.
 */
export function placeChecks(article: Article, checks: ClaimCheck[]): { fields: Map<FieldKey, Segment[]>; unplaced: number[] } {
  const used = new Set<number>()
  const fields = new Map<FieldKey, Segment[]>()

  for (const [key, text] of articleFields(article)) {
    // Where each still unused check's sentence sits in this field.
    const hits: { start: number; end: number; check: number }[] = []
    checks.forEach((c, i) => {
      if (used.has(i)) return
      const sentence = c.sentence.trim()
      const start = sentence ? text.indexOf(sentence) : -1
      if (start < 0 || hits.some((h) => start < h.end && start + sentence.length > h.start)) return
      hits.push({ start, end: start + sentence.length, check: i })
      used.add(i)
    })
    hits.sort((a, b) => a.start - b.start)

    const segments: Segment[] = []
    let at = 0
    for (const h of hits) {
      if (h.start > at) segments.push({ text: text.slice(at, h.start) })
      segments.push({ text: text.slice(h.start, h.end), check: h.check })
      at = h.end
    }
    if (at < text.length) segments.push({ text: text.slice(at) })
    fields.set(key, segments)
  }

  return { fields, unplaced: checks.map((_, i) => i).filter((i) => !used.has(i)) }
}
