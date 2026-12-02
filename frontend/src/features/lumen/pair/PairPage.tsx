import { ArrowLeft, Loader2 } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { useLibrary } from '../../../hooks/useLibrary'
import { api, errorMessage } from '../../../lib/api'
import { plural } from '../../../lib/format'
import { paths, type PairStep } from '../../../lib/paths'
import type { ContextDetail } from '../../../lib/types'
import { indexFacts } from '../shared/factIndex'
import { roleOfFact } from '../shared/roles'
import { StepHeader } from '../shared/StepHeader'
import { STEP } from '../shared/steps'
import { FactsStep } from './FactsStep'
import { IdeasStep, type PairTask } from './IdeasStep'
import type { SourceFocus } from './SourcesPanel'

/**
 * One saved PDF pair, steps 2 and 3 of Lumen: review the facts next to the PDFs, then pick an idea and write.
 * Both steps live in this one component (mounted with `key={id}`), so switching keeps the loaded pair, the typed
 * angle and the fact in focus.
 */
export function PairPage({ id, step }: { id: string; step: PairStep }) {
  const navigate = useNavigate()
  const { history, refresh } = useLibrary()
  const [detail, setDetail] = useState<ContextDetail | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [angle, setAngle] = useState('')
  const [busy, setBusy] = useState<PairTask | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [focus, setFocus] = useState<SourceFocus>({ role: 'sender', page: 1, key: 0 })

  useEffect(() => {
    api.contexts
      .get(id)
      .then(setDetail)
      .catch((e: unknown) => setLoadError(errorMessage(e, 'These PDFs do not exist (any more).')))
  }, [id])

  const facts = useMemo(() => indexFacts(detail), [detail])

  async function run(task: PairTask, work: () => Promise<void>) {
    setBusy(task)
    setError(null)
    try {
      await work()
    } catch (e) {
      setError(errorMessage(e))
    } finally {
      setBusy(null)
      void refresh() // the history and article counts changed
    }
  }

  const moreIdeas = () =>
    run('ideas', async () => {
      const res = await api.contexts.moreIdeas(id)
      setDetail((d) => (d ? { ...d, ideas: res.ideas } : d))
    })

  const writeArticle = () =>
    run('write', async () => {
      const article = await api.articles.create(id, angle.trim())
      navigate(paths.article(article.article_id))
    })

  // A new key on every click, so clicking the same fact again highlights it again.
  const focusOn = (next: Omit<SourceFocus, 'key'>) => setFocus((prev) => ({ ...next, key: prev.key + 1 }))

  /** A fact chip on an idea: go to step 2 with that quote highlighted (the browser's back button returns). */
  const showFact = (factId: string) => {
    const found = facts.get(factId)
    if (!found) return
    focusOn({ role: roleOfFact(factId), page: found.fact.page, factId })
    navigate(paths.facts(id))
  }

  if (loadError) return <Alert tone="bad">{loadError}</Alert>
  if (!detail) return <Loader2 className="animate-spin text-muted" aria-label="Loading" />

  const unreadable = [detail.sender, detail.receiver].filter((d) => d.unreadable_pages.length > 0)

  return (
    <div className="mx-auto max-w-[1600px] space-y-5">
      {/* The pair, where the user is (the steps are links), and the way to new PDFs. */}
      <StepHeader
        title={
          <>
            {detail.sender.company} <span className="text-muted">→</span> {detail.receiver.company}
          </>
        }
        titleText={`${detail.sender.company} → ${detail.receiver.company}`}
        subtitle={`${detail.sender.facts + detail.receiver.facts} facts · ${plural(detail.articles, 'article')} written from these PDFs`}
        contextId={id}
        current={step === 'facts' ? STEP.facts : STEP.ideas}
        actions={
          <Button variant="secondary" icon={<ArrowLeft size={16} />} onClick={() => navigate(paths.lumen)} disabled={!!busy}>
            New PDFs
          </Button>
        }
      />

      {unreadable.length > 0 && (
        <Alert tone="warn">
          {unreadable.map((d) => (
            <p key={d.document_id}>
              <b>{d.company}</b>: page {d.unreadable_pages.join(', ')} could not be read (blank, or OCR failed). Facts from{' '}
              {d.unreadable_pages.length === 1 ? 'that page are' : 'those pages are'} missing.
            </p>
          ))}
        </Alert>
      )}

      {step === 'facts' ? (
        <FactsStep detail={detail} focus={focus} onFocus={focusOn} onNext={() => navigate(paths.ideas(id))} />
      ) : (
        <IdeasStep
          detail={detail}
          facts={facts}
          articles={history.filter((a) => a.context_id === id)}
          angle={angle}
          onAngle={setAngle}
          busy={busy}
          error={error}
          onMoreIdeas={moreIdeas}
          onWrite={writeArticle}
          onShowFact={showFact}
        />
      )}
    </div>
  )
}
