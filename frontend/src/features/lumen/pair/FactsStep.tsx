import { ArrowRight } from 'lucide-react'
import { Button } from '../../../components/ui/Button'
import { Card } from '../../../components/ui/Card'
import type { ContextDetail } from '../../../lib/types'
import { SourcesPanel, type SourceFocus } from './SourcesPanel'

type Props = {
  detail: ContextDetail
  focus: SourceFocus
  /** Show another document, page or fact (a new highlight even for the same fact). */
  onFocus: (focus: Omit<SourceFocus, 'key'>) => void
  onNext: () => void
}

/** Step 2: the editor checks what the AI read (each fact next to its quote in the PDF) before anything is written. */
export function FactsStep({ detail, focus, onFocus, onNext }: Props) {
  return (
    <Card className="p-4 sm:p-5">
      {/* A fixed height: the PDF and the facts scroll inside and fill the screen. */}
      <div className="h-[calc(100dvh-13rem)] min-h-[460px]">
        <SourcesPanel
          docs={{
            sender: { doc: detail.sender, facts: detail.sender_facts },
            receiver: { doc: detail.receiver, facts: detail.receiver_facts },
          }}
          focus={focus}
          onFocus={onFocus}
          action={
            <Button onClick={onNext} className="shadow-lg shadow-brand/25">
              Facts look good: pick an idea <ArrowRight size={16} />
            </Button>
          }
        />
      </div>
    </Card>
  )
}
