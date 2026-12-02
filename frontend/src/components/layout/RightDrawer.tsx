import type { ReactNode } from 'react'
import { cn } from '../../lib/cn'

type Props = {
  title: string
  open: boolean
  /** Only used on a phone: tapping the backdrop closes the drawer. The header button is the normal toggle. */
  onClose: () => void
  children: ReactNode
}

/**
 * Full-height panel on the right, the mirror of the left sidebar.
 * Desktop: slides open by animating its width and pushes the page. Phone: slides over the page with a backdrop.
 */
export function RightDrawer({ title, open, onClose, children }: Props) {
  return (
    <>
      {open && <div className="fixed inset-0 z-20 bg-black/40 md:hidden" onClick={onClose} aria-hidden />}
      <aside
        aria-label={title}
        aria-hidden={!open}
        inert={!open}
        className={cn(
          'fixed inset-y-0 right-0 z-30 overflow-hidden border-line bg-panel transition-[width,transform] duration-200',
          'w-72 max-w-[85vw] md:static md:max-w-none md:translate-x-0',
          open ? 'translate-x-0 border-l' : 'translate-x-full md:w-0',
        )}
      >
        {/* Fixed inner width, so the content does not squeeze while the width animates. */}
        <div className="flex h-full w-72 max-w-[85vw] flex-col">
          <div className="flex h-14 shrink-0 items-center border-b border-line px-4">
            <h2 className="font-mono text-[11px] uppercase tracking-wider text-muted">{title}</h2>
          </div>
          <div className="min-h-0 flex-1 overflow-y-auto p-2">{children}</div>
        </div>
      </aside>
    </>
  )
}
