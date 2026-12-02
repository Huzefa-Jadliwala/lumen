import { useCallback, useRef, useState } from 'react'
import { ROLES, type Role } from '../shared/roles'
import { renderPdfPreview, type PdfPreview } from './pdfPreview'
import { validatePdf } from './validatePdf'

/** One upload box: the file, its page-1 preview (once rendered) and a problem with it, if any. */
export type Slot = { file: File | null; preview: PdfPreview | null; error: string | null }

const EMPTY: Slot = { file: null, preview: null, error: null }

/** The sender + receiver pair on the start screen: checks every file, renders its preview, swaps roles. */
export function usePdfPair() {
  const [slots, setSlots] = useState<Record<Role, Slot>>({ sender: EMPTY, receiver: EMPTY })
  // A newer file for the same role wins, even if an older preview finishes later.
  const latest = useRef<Record<Role, File | null>>({ sender: null, receiver: null })

  const put = useCallback(async (role: Role, file: File) => {
    latest.current[role] = file
    const error = await validatePdf(file)
    if (latest.current[role] !== file) return
    if (error) {
      latest.current[role] = null
      setSlots((s) => ({ ...s, [role]: { ...EMPTY, error } }))
      return
    }
    setSlots((s) => ({ ...s, [role]: { file, preview: null, error: null } }))
    const preview = await renderPdfPreview(file).catch(() => null) // no preview is fine; the backend reads it anyway
    // Found by file, not by role: the user may have swapped the boxes while the preview was rendering.
    setSlots((s) => ({
      sender: s.sender.file === file ? { ...s.sender, preview } : s.sender,
      receiver: s.receiver.file === file ? { ...s.receiver, preview } : s.receiver,
    }))
  }, [])

  const clear = useCallback((role: Role) => {
    latest.current[role] = null
    setSlots((s) => ({ ...s, [role]: EMPTY }))
  }, [])

  const swap = useCallback(() => {
    latest.current = { sender: latest.current.receiver, receiver: latest.current.sender }
    setSlots((s) => ({ sender: s.receiver, receiver: s.sender }))
  }, [])

  /** Files dropped anywhere on the page: two fill both boxes in order, one fills the first empty box. */
  const putMany = useCallback(
    (files: File[]): string | null => {
      if (files.length >= 2) {
        void put('sender', files[0])
        void put('receiver', files[1])
        return null
      }
      const empty = ROLES.find((r) => !slots[r].file)
      if (!empty) return 'Both boxes are full. Drop the PDF on the box you want to replace.'
      void put(empty, files[0])
      return null
    },
    [put, slots],
  )

  return { slots, put, putMany, clear, swap, ready: Boolean(slots.sender.file && slots.receiver.file) }
}
