import { Download, FilePlus2, Loader2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { buttonClass } from '../../../components/ui/buttonStyles'
import { api, errorMessage } from '../../../lib/api'
import { paths } from '../../../lib/paths'
import type { ArticleResponse, ContextDetail } from '../../../lib/types'
import { StepHeader } from '../shared/StepHeader'
import { STEP } from '../shared/steps'
import { ArticleView } from './ArticleView'

/** Step 4: one article and its proof. Mounted with `key={id}`, so every article starts with empty state. */
export function ArticlePage({ id }: { id: string }) {
  const navigate = useNavigate()
  const [data, setData] = useState<ArticleResponse | null>(null)
  // The PDF pair's facts and documents, for the evidence; null if that pair is gone.
  const [detail, setDetail] = useState<ContextDetail | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.articles
      .get(id)
      .then((article) => {
        setData(article)
        // Without its PDF pair the article still shows; only the evidence is missing.
        api.contexts.get(article.context_id).then(setDetail, () => setDetail(null))
      })
      .catch((e: unknown) => setError(errorMessage(e, 'This article does not exist (any more).')))
  }, [id])

  if (error) return <Alert tone="bad">{error}</Alert>
  if (!data) return <Loader2 className="animate-spin text-muted" aria-label="Loading" />

  const ctx = data.context_id

  return (
    <div className="mx-auto max-w-[1600px] space-y-5">
      {/* Like steps 2 and 3: the article, where the user is, and what to do with it. */}
      <StepHeader
        title={data.article.headline}
        titleText={data.article.headline}
        subtitle={`${data.sender_company} → ${data.receiver_company}`}
        contextId={ctx}
        current={STEP.article}
        actions={
          <>
            {/* Same PDFs, new angle: back to step 3, so nothing is uploaded or read again. */}
            <Button variant="secondary" size="sm" onClick={() => navigate(paths.ideas(ctx))} icon={<FilePlus2 size={14} />}>
              New article
            </Button>
            {/* A link that looks like a button (a <button> inside an <a> is not valid HTML). */}
            <a href={api.articles.pdfUrl(data.article_id)} download className={buttonClass('primary', 'sm')}>
              <Download size={14} />
              Download PDF
            </a>
          </>
        }
      />
      <ArticleView data={data} detail={detail} />
    </div>
  )
}
