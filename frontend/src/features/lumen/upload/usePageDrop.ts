import { useRef, useState, type DragEvent } from 'react'

/**
 * Files dragged anywhere over the page: `active` while they hover (to show the drop overlay), `onFiles` on drop.
 * Spread `handlers` on the page's root element. A counter, because dragenter/leave also fire for every child element.
 */
export function usePageDrop(onFiles: (files: File[]) => void) {
  const depth = useRef(0)
  const [active, setActive] = useState(false)
  const hasFiles = (e: DragEvent) => e.dataTransfer.types.includes('Files')

  const handlers = {
    onDragEnter: (e: DragEvent) => {
      if (!hasFiles(e)) return
      depth.current += 1
      setActive(true)
    },
    onDragLeave: (e: DragEvent) => {
      if (!hasFiles(e)) return
      depth.current = Math.max(0, depth.current - 1)
      if (depth.current === 0) setActive(false)
    },
    onDragOver: (e: DragEvent) => {
      if (hasFiles(e)) e.preventDefault() // allows dropping
    },
    // Capture: runs even when an upload box handles the drop itself.
    onDropCapture: () => {
      depth.current = 0
      setActive(false)
    },
    onDrop: (e: DragEvent) => {
      e.preventDefault()
      const files = [...e.dataTransfer.files]
      if (files.length > 0) onFiles(files)
    },
  }
  return { active, handlers }
}
