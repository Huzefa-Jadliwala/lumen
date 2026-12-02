import { useEffect, type RefObject } from 'react'

/**
 * Closes a popup: calls `onDismiss` on Escape and, when `inside` is given, on a mouse-down outside that element.
 * Listens only while `active` (the popup is open).
 */
export function useDismiss(active: boolean, onDismiss: () => void, inside?: RefObject<HTMLElement | null>): void {
  useEffect(() => {
    if (!active) return
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onDismiss()
    const onMouseDown = (e: MouseEvent) => inside?.current && !inside.current.contains(e.target as Node) && onDismiss()
    document.addEventListener('keydown', onKey)
    if (inside) document.addEventListener('mousedown', onMouseDown)
    return () => {
      document.removeEventListener('keydown', onKey)
      document.removeEventListener('mousedown', onMouseDown)
    }
  }, [active, onDismiss, inside])
}
