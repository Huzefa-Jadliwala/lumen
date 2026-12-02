import { useState, type ReactNode } from 'react'
import { Modal } from './Modal'

/** How many items the section shows itself: one row of the three-column card grid. */
const PREVIEW_COUNT = 3

type Props<T> = {
  title: string
  items: T[]
  /** Renders the first few items in the section. */
  preview: (shown: T[]) => ReactNode
  /** Renders every item in the "Show all" dialog. */
  all: (items: T[]) => ReactNode
  modalTitle: string
  wideModal?: boolean
}

/** A titled list that shows its first few items; "Show all (n)" opens the full list in a dialog. Nothing when empty. */
export function ShowAllSection<T>({ title, items, preview, all, modalTitle, wideModal = false }: Props<T>) {
  const [showAll, setShowAll] = useState(false)
  if (items.length === 0) return null

  return (
    <section className="space-y-3">
      <div className="flex items-baseline justify-between">
        <h2 className="font-semibold">{title}</h2>
        {items.length > PREVIEW_COUNT && (
          <button onClick={() => setShowAll(true)} className="text-sm text-muted transition hover:text-brand">
            Show all ({items.length})
          </button>
        )}
      </div>
      {preview(items.slice(0, PREVIEW_COUNT))}
      {showAll && (
        <Modal title={modalTitle} onClose={() => setShowAll(false)} wide={wideModal}>
          {all(items)}
        </Modal>
      )}
    </section>
  )
}
