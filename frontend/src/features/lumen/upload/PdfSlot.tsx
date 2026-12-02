import { FileUp, Loader2, X } from 'lucide-react'
import { useState, type DragEvent } from 'react'
import { cn } from '../../../lib/cn'
import { formatBytes, plural } from '../../../lib/format'
import { ROLE, type Role } from '../shared/roles'
import type { Slot } from './usePdfPair'

type Props = { role: Role; slot: Slot; onFile: (file: File) => void; onClear: () => void; disabled?: boolean }

/** One upload box. Empty: a drop target. Filled: page-1 preview, page count and size. Click or drop to replace. */
export function PdfSlot({ role, slot, onFile, onClear, disabled }: Props) {
  const [over, setOver] = useState(false)
  const { label, hint, text, soft } = ROLE[role]
  const { file, preview, error } = slot

  const onDrop = (e: DragEvent) => {
    e.preventDefault()
    e.stopPropagation() // handled here, not by the page-wide drop
    setOver(false)
    const dropped = e.dataTransfer.files[0]
    if (dropped) onFile(dropped)
  }

  return (
    <div className="flex min-w-0 flex-col gap-1.5">
      <label
        onDragOver={(e) => {
          e.preventDefault()
          e.stopPropagation()
          setOver(true)
        }}
        onDragLeave={() => setOver(false)}
        onDrop={onDrop}
        className={cn(
          'group relative flex h-48 cursor-pointer items-center gap-4 rounded-xl border-2 p-4 transition',
          over && 'scale-[1.01] border-brand bg-brand-soft',
          !over && file && 'border-solid border-line bg-panel hover:border-brand/60',
          !over && !file && 'border-dashed border-line hover:border-brand hover:bg-brand-soft',
          !over && error && 'border-bad/60',
          disabled && 'pointer-events-none opacity-60',
        )}
      >
        {file ? (
          <>
            <div className="grid h-full w-28 shrink-0 place-items-center overflow-hidden rounded-md border border-line bg-white shadow-sm">
              {preview ? (
                <img src={preview.image} alt={`Page 1 of ${file.name}`} className="h-full w-full object-cover object-top" />
              ) : (
                <Loader2 size={18} className="animate-spin text-muted" />
              )}
            </div>
            <div className="min-w-0 flex-1">
              <p className={cn('font-mono text-[11px] uppercase tracking-wider', text)}>{label}</p>
              <p className="truncate font-semibold" title={file.name}>
                {file.name}
              </p>
              <p className="mt-0.5 font-mono text-xs text-muted">
                {preview ? `${plural(preview.pages, 'page')} · ` : ''}
                {formatBytes(file.size)}
              </p>
              <p className="mt-3 text-xs text-muted opacity-0 transition group-hover:opacity-100">Click or drop to replace</p>
            </div>
            <button
              type="button"
              onClick={(e) => {
                e.preventDefault() // do not open the file picker of the label
                onClear()
              }}
              title={`Remove the ${label.toLowerCase()} PDF`}
              aria-label={`Remove the ${label.toLowerCase()} PDF`}
              className="absolute top-2 right-2 rounded-md p-1 text-muted transition hover:bg-hover hover:text-ink"
            >
              <X size={16} />
            </button>
          </>
        ) : (
          <div className="flex w-full flex-col items-center gap-2 text-center">
            <span className={cn('grid h-11 w-11 place-items-center rounded-full transition group-hover:scale-110', soft)}>
              <FileUp size={20} />
            </span>
            <span>
              <span className="block font-semibold">{label} PDF</span>
              <span className="block text-xs text-muted">{hint}</span>
            </span>
            <span className="font-mono text-[11px] text-muted">Drop here or click to choose</span>
          </div>
        )}
        <input
          type="file"
          accept="application/pdf,.pdf"
          className="sr-only"
          disabled={disabled}
          onChange={(e) => {
            const chosen = e.target.files?.[0]
            if (chosen) onFile(chosen)
            e.target.value = '' // choosing the same file again still fires
          }}
        />
      </label>
      {error && <p className="px-1 text-xs text-bad">{error}</p>}
    </div>
  )
}
