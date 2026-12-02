import { ArrowRight, Sparkles } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Card } from '../../../components/ui/Card'
import { ElapsedTimer } from '../../../components/ui/ElapsedTimer'
import { ShowAllSection } from '../../../components/ui/ShowAllSection'
import { useLibrary } from '../../../hooks/useLibrary'
import { api, errorMessage } from '../../../lib/api'
import { cn } from '../../../lib/cn'
import { paths } from '../../../lib/paths'
import { RecentPairs } from './RecentPairs'
import { SavedPairList } from './SavedPairList'
import { STEP } from '../shared/steps'
import { StepStrip } from '../shared/StepStrip'
import { UploadPair } from './UploadPair'
import { usePageDrop } from './usePageDrop'
import { usePdfPair } from './usePdfPair'

/** Start screen: always a fresh upload. Recent PDF pairs are one click away below it. */
export function UploadPage() {
  const navigate = useNavigate()
  const { contexts, refresh } = useLibrary()
  const pair = usePdfPair()
  const [busy, setBusy] = useState(false)
  const [loadingSamples, setLoadingSamples] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [hint, setHint] = useState<string | null>(null)
  const drag = usePageDrop((files) => setHint(pair.putMany(files)))

  const { sender, receiver } = pair.slots

  async function readPdfs() {
    if (!sender.file || !receiver.file) return
    setBusy(true)
    setError(null)
    try {
      const created = await api.contexts.create(sender.file, receiver.file)
      void refresh()
      navigate(paths.facts(created.context_id)) // a new pair: review what was read first
    } catch (e) {
      setError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  async function useSamples() {
    setLoadingSamples(true)
    setError(null)
    try {
      const [s, r] = await Promise.all([api.samples.get('sender'), api.samples.get('receiver')])
      void pair.put('sender', s)
      void pair.put('receiver', r)
    } catch (e) {
      setError(`Could not load the sample PDFs: ${errorMessage(e)}`)
    } finally {
      setLoadingSamples(false)
    }
  }

  const openPair = (contextId: string) => navigate(paths.ideas(contextId))

  // The button says what is missing instead of only being greyed out.
  const label = busy
    ? 'Reading PDFs, extracting facts, finding ideas…'
    : !sender.file
      ? 'Add the sender PDF'
      : !receiver.file
        ? 'Add the receiver PDF'
        : 'Read PDFs'

  return (
    <div {...drag.handlers} className="relative min-h-full">
      {drag.active && !busy && (
        <div className="pointer-events-none fixed inset-3 z-40 rounded-2xl border-2 border-dashed border-brand bg-brand-soft/40">
          <span className="absolute top-4 left-1/2 -translate-x-1/2 rounded-full bg-brand px-4 py-1.5 text-sm font-medium text-white shadow-lg">
            Drop one or two PDFs
          </span>
        </div>
      )}

      <div className="mx-auto max-w-4xl space-y-8 pt-4">
        <header className="space-y-4 text-center">
          <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
            Two company PDFs in.
            <br />
            <span className="text-brand">A fact-checked newsletter article out.</span>
          </h1>
          <StepStrip current={STEP.upload} />
        </header>

        {error && <Alert tone="bad">{error}</Alert>}
        {hint && <Alert tone="warn">{hint}</Alert>}

        <Card className="space-y-5 p-5 sm:p-6">
          <UploadPair
            slots={pair.slots}
            onFile={(role, file) => {
              setHint(null)
              void pair.put(role, file)
            }}
            onClear={pair.clear}
            onSwap={pair.swap}
            disabled={busy}
          />
          <div className="flex flex-col items-center gap-2">
            <Button
              onClick={readPdfs}
              disabled={!pair.ready}
              loading={busy}
              className={cn('h-11 min-w-56 px-6', pair.ready && !busy && 'shadow-lg shadow-brand/25')}
            >
              {label}
              {pair.ready && !busy && <ArrowRight size={16} />}
            </Button>
            {busy && (
              <p className="flex items-center gap-2 text-xs text-muted">
                Usually 20 to 60 seconds <ElapsedTimer />
              </p>
            )}
            {!busy && !pair.ready && (
              <button
                onClick={useSamples}
                disabled={loadingSamples}
                className="flex items-center gap-1.5 text-sm text-muted transition hover:text-brand disabled:opacity-50"
              >
                <Sparkles size={14} />
                {loadingSamples ? 'Loading sample PDFs…' : 'or try it with sample PDFs (ML6 → DHL)'}
              </button>
            )}
          </div>
        </Card>

        <ShowAllSection
          title="Continue where you left off"
          items={contexts}
          preview={(shown) => <RecentPairs contexts={shown} onSelect={openPair} disabled={busy} />}
          modalTitle="All PDF pairs"
          all={(all) => <SavedPairList contexts={all} onSelect={openPair} />}
        />
      </div>
    </div>
  )
}
