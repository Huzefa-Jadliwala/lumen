import { ArrowRight } from 'lucide-react'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Card } from '../../../components/ui/Card'
import { ElapsedTimer } from '../../../components/ui/ElapsedTimer'
import { TextField } from '../../../components/ui/TextField'
import type { ArticleSummary, ContextDetail } from '../../../lib/types'
import type { FactIndex } from '../shared/factIndex'
import { PairArticles } from './PairArticles'
import { IdeasPanel } from './IdeasPanel'

/** Same limits as the backend's article request (`prompt` in backend/lumen/schemas/article.py). */
const ANGLE_MIN_CHARS = 3
const ANGLE_MAX_CHARS = 500

/** The slow AI task running on this screen, if any: finding more ideas or writing the article. */
export type PairTask = 'ideas' | 'write'

type Props = {
  detail: ContextDetail
  facts: FactIndex
  /** Articles already written from this pair. */
  articles: ArticleSummary[]
  angle: string
  onAngle: (angle: string) => void
  busy: PairTask | null
  error: string | null
  onMoreIdeas: () => Promise<void>
  onWrite: () => void
  onShowFact: (factId: string) => void
}

/** Step 3: pick one of the suggested angles (or type one), then write the article. */
export function IdeasStep({ detail, facts, articles, angle, onAngle, busy, error, onMoreIdeas, onWrite, onShowFact }: Props) {
  const canWrite = angle.trim().length >= ANGLE_MIN_CHARS

  return (
    <>
      <Card className="space-y-5 p-5 sm:p-6">
        {error && <Alert tone="bad">{error}</Alert>}
        <IdeasPanel
          ideas={detail.ideas}
          facts={facts}
          onShowFact={onShowFact}
          selected={angle.trim()}
          onPick={onAngle}
          onMore={onMoreIdeas}
          loadingMore={busy === 'ideas'}
          disabled={busy === 'write'}
        />
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="min-w-0 flex-1">
            <TextField
              label="Angle of the article"
              hint="Pick an idea or write your own line. Lumen only uses facts from the two PDFs."
              placeholder="e.g. how document AI can cut customs delays"
              value={angle}
              maxLength={ANGLE_MAX_CHARS}
              onChange={(e) => onAngle(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && canWrite && !busy && onWrite()}
              disabled={!!busy}
            />
          </div>
          <div className="sm:mb-6">
            {/* Says what is missing instead of only being greyed out. */}
            <Button
              onClick={onWrite}
              disabled={!canWrite || busy === 'ideas'}
              loading={busy === 'write'}
              className={canWrite && !busy ? 'shadow-lg shadow-brand/25' : undefined}
            >
              {busy === 'write' ? 'Writing, checking…' : canWrite ? 'Generate article' : 'Pick an idea or write an angle'}
              {canWrite && !busy && <ArrowRight size={16} />}
            </Button>
          </div>
        </div>
        {busy === 'write' && (
          <p className="-mt-3 flex items-center justify-end gap-2 text-xs text-muted">
            Writing, then checking every sentence; usually 20 to 40 seconds <ElapsedTimer />
          </p>
        )}
      </Card>
      <PairArticles articles={articles} />
    </>
  )
}
