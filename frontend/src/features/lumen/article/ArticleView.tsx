import { useMemo, useState } from 'react'
import { Card } from '../../../components/ui/Card'
import { JsonView } from '../../../components/ui/JsonView'
import { SegmentedControl } from '../../../components/ui/SegmentedControl'
import { api } from '../../../lib/api'
import type { ArticleResponse, ContextDetail } from '../../../lib/types'
import { ArticlePreview } from './ArticlePreview'
import { EvidencePanel } from './EvidencePanel'
import { QualityCard } from './QualityCard'
import { placeChecks } from './sentences'

type View = 'preview' | 'pdf' | 'json'

const VIEWS: { value: View; label: string }[] = [
  { value: 'preview', label: 'Preview' },
  { value: 'pdf', label: 'PDF' },
  { value: 'json', label: 'Template JSON' },
]

type Props = { data: ArticleResponse; detail: ContextDetail | null }

/** The evidence view: the article with marked sentences on the left; the checks and the proof on the right. */
export function ArticleView({ data, detail }: Props) {
  const [view, setView] = useState<View>('preview')
  const { fields, unplaced } = useMemo(() => placeChecks(data.article, data.report.fact_checks), [data])
  const checks = data.report.fact_checks
  // Start at the first problem, if there is one: problems are never hidden.
  const [selected, setSelected] = useState<number | null>(() => {
    const bad = checks.findIndex((c) => c.verdict === 'unsupported')
    return bad >= 0 ? bad : null
  })
  const unplacedProblems = unplaced.filter((i) => checks[i].verdict === 'unsupported')

  return (
    <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(420px,0.85fr)]">
      <Card className="min-w-0">
        {/* Same top row as Review facts: what it is on the left, the centered switch. */}
        <div className="grid items-center gap-3 border-b border-line px-4 py-3 md:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)]">
          <span className="truncate font-mono text-xs text-muted">
            Newsletter · {data.sender_company} for {data.receiver_company}
          </span>
          <SegmentedControl label="View" value={view} options={VIEWS} onChange={setView} />
        </div>
        <div>
          {view === 'preview' && <ArticlePreview data={data} fields={fields} selected={selected} onSelect={setSelected} />}
          {view === 'pdf' && <iframe src={api.articles.pdfUrl(data.article_id)} title="Article PDF" className="h-[75vh] w-full rounded-b-xl" />}
          {view === 'json' && <JsonView value={data.article} />}
        </div>
      </Card>

      {/* Sticky, so the proof stays in view while reading a long article. */}
      <aside className="flex flex-col gap-3 xl:sticky xl:top-0 xl:h-[calc(100dvh-10rem)]">
        <QualityCard data={data} />
        {unplacedProblems.length > 0 && (
          <div className="rounded-xl border border-warn/40 bg-warn/10 p-3 text-xs">
            <p className="mb-1 font-semibold text-warn">Not backed, and not found word for word in the text:</p>
            {unplacedProblems.map((i) => (
              <button key={i} onClick={() => setSelected(i)} className="block text-left hover:underline">
                “{checks[i].sentence}”
              </button>
            ))}
          </div>
        )}
        <div className="min-h-[420px] flex-1">
          <EvidencePanel check={selected === null ? null : checks[selected]} detail={detail} />
        </div>
      </aside>
    </div>
  )
}
