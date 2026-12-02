import { Check, X } from 'lucide-react'
import { cn } from '../../../lib/cn'
import { formatTokens, plural } from '../../../lib/format'
import type { ArticleResponse } from '../../../lib/types'

/** Everything about the checks in one card: the verdict, sentences backed, template rules, and the tokens used. */
export function QualityCard({ data }: { data: ArticleResponse }) {
  const { report, usage } = data
  const claims = report.fact_checks.filter((c) => c.verdict !== 'no_factual_claim')
  const backed = claims.filter((c) => c.verdict === 'supported').length
  const repairs = report.rounds - 1 // round 1 is the first draft

  return (
    <section className={cn('space-y-3 rounded-xl border p-4', report.passed ? 'border-ok/30 bg-ok/10' : 'border-warn/40 bg-warn/10')}>
      <div>
        <p className={cn('font-semibold', report.passed ? 'text-ok' : 'text-warn')}>
          {report.passed ? 'Passed all checks' : 'Needs editor review'}
        </p>
        <p className="text-sm">
          {backed} of {claims.length} factual sentences backed by the PDFs ·{' '}
          {repairs === 0 ? 'right first time' : `fixed in ${plural(repairs, 'repair round')}`}
        </p>
      </div>
      <ul className="flex flex-wrap gap-1.5">
        {report.template_rules.map((r) => (
          <li
            key={r.rule}
            title={`${r.rule} (${r.detail})`}
            className={cn(
              'flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] font-medium',
              r.ok ? 'bg-panel/70 text-ink' : 'bg-bad/15 text-bad',
            )}
          >
            {r.ok ? <Check size={12} className="text-ok" /> : <X size={12} />}
            {/* The rule's short name, e.g. "call_to_action" of "call_to_action: max 15 words". */}
            {r.rule.split(':')[0]} <span className="text-muted">{r.detail}</span>
          </li>
        ))}
      </ul>
      {report.fact_selection && (
        <p className="text-xs text-muted" title={report.fact_selection.fact_ids.join(', ')}>
          The writer saw {report.fact_selection.fact_ids.length} of {report.fact_selection.total} facts, picked for this
          angle.
        </p>
      )}
      <p className="font-mono text-[11px] text-muted">
        {formatTokens(usage.total_tokens)} tokens · {usage.calls} AI calls · angle “{data.prompt}”
      </p>
    </section>
  )
}
