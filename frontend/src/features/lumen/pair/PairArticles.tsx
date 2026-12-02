import { ArrowRight } from 'lucide-react'
import { useNavigate } from 'react-router'
import { Badge } from '../../../components/ui/Badge'
import { CardButton, CardGrid } from '../../../components/ui/CardGrid'
import { ShowAllSection } from '../../../components/ui/ShowAllSection'
import { formatTime } from '../../../lib/format'
import { paths } from '../../../lib/paths'
import type { ArticleSummary } from '../../../lib/types'

/** Articles already written from this PDF pair, newest first, so they are one click away without the History drawer. */
export function PairArticles({ articles }: { articles: ArticleSummary[] }) {
  return (
    <ShowAllSection
      title="Articles from these PDFs"
      items={articles}
      preview={(shown) => <ArticleCards articles={shown} />}
      modalTitle="Articles from these PDFs"
      all={(all) => <ArticleCards articles={all} />}
      wideModal
    />
  )
}

function ArticleCards({ articles }: { articles: ArticleSummary[] }) {
  const navigate = useNavigate()
  return (
    <CardGrid items={articles} itemKey={(a) => a.article_id}>
      {(a) => (
        <CardButton onClick={() => navigate(paths.article(a.article_id))} className="h-full flex-col gap-1.5">
          <span className="flex items-center gap-2">
            <Badge tone={a.passed ? 'ok' : 'warn'}>{a.passed ? 'Passed' : 'Needs review'}</Badge>
            <span className="flex-1 font-mono text-[11px] text-muted">{formatTime(a.created_at)}</span>
            <ArrowRight size={14} className="text-muted transition group-hover:translate-x-0.5 group-hover:text-brand" />
          </span>
          <span className="line-clamp-2 text-sm font-semibold">{a.headline}</span>
          <span className="truncate text-xs text-muted" title={a.prompt}>
            Angle: {a.prompt}
          </span>
        </CardButton>
      )}
    </CardGrid>
  )
}
