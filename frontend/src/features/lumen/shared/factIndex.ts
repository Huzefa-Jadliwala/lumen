// Every fact of a PDF pair by its id (S1, R4 ...), so a fact chip or "show in PDF" can find it in one step.
import type { ContextDetail, Fact } from '../../../lib/types'

export type FactIndex = Map<string, { fact: Fact; company: string }>

export function indexFacts(detail: ContextDetail | null): FactIndex {
  const byId: FactIndex = new Map()
  for (const sheet of detail ? [detail.sender_facts, detail.receiver_facts] : []) {
    for (const fact of sheet.facts) byId.set(fact.id, { fact, company: sheet.company_name })
  }
  return byId
}
