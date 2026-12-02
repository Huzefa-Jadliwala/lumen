import { ArrowLeftRight, ArrowRight } from 'lucide-react'
import type { Role } from '../shared/roles'
import { PdfSlot } from './PdfSlot'
import type { Slot } from './usePdfPair'

type Props = {
  slots: Record<Role, Slot>
  onFile: (role: Role, file: File) => void
  onClear: (role: Role) => void
  onSwap: () => void
  disabled?: boolean
}

/** Sender → receiver, side by side: the arrow shows who writes to whom, the button swaps them. */
export function UploadPair({ slots, onFile, onClear, onSwap, disabled }: Props) {
  const canSwap = Boolean(slots.sender.file || slots.receiver.file) && !disabled
  return (
    <div className="grid items-start gap-3 md:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)]">
      <PdfSlot role="sender" slot={slots.sender} onFile={(f) => onFile('sender', f)} onClear={() => onClear('sender')} disabled={disabled} />
      <div className="flex items-center justify-center gap-2 md:h-48 md:flex-col">
        <ArrowRight size={20} className="rotate-90 text-brand md:rotate-0" aria-hidden />
        <button
          type="button"
          onClick={onSwap}
          disabled={!canSwap}
          title="Swap sender and receiver"
          aria-label="Swap sender and receiver"
          className="rounded-full border border-line bg-panel p-1.5 text-muted transition hover:border-brand hover:text-brand disabled:opacity-40 disabled:hover:border-line disabled:hover:text-muted"
        >
          <ArrowLeftRight size={14} />
        </button>
      </div>
      <PdfSlot role="receiver" slot={slots.receiver} onFile={(f) => onFile('receiver', f)} onClear={() => onClear('receiver')} disabled={disabled} />
    </div>
  )
}
