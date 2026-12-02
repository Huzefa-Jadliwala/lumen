import { X } from 'lucide-react'
import type { ReactNode } from 'react'
import { cn } from '../../lib/cn'
import { useDismiss } from './useDismiss'

type Props = { title: ReactNode; onClose: () => void; children: ReactNode; wide?: boolean }

/** A dialog over the page. Closes with Escape, the X button or a click on the backdrop. */
export function Modal({ title, onClose, children, wide = false }: Props) {
  useDismiss(true, onClose)

  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/50 p-4" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-label={typeof title === 'string' ? title : undefined}
        onClick={(e) => e.stopPropagation()}
        className={cn('flex max-h-[85vh] w-full flex-col overflow-hidden rounded-xl border border-line bg-panel shadow-2xl', wide ? 'max-w-3xl' : 'max-w-xl')}
      >
        <header className="flex items-center gap-3 border-b border-line px-5 py-3">
          <h2 className="min-w-0 flex-1 truncate font-semibold">{title}</h2>
          <button onClick={onClose} autoFocus className="rounded-md p-1.5 text-muted hover:bg-hover hover:text-ink" aria-label="Close">
            <X size={16} />
          </button>
        </header>
        <div className="overflow-y-auto p-5">{children}</div>
      </div>
    </div>
  )
}
