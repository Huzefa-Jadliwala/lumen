import type { PDFDocumentProxy, RenderTask } from 'pdfjs-dist'
import { useEffect, useRef } from 'react'
import { loadPdfjs } from '../../lib/pdfjs'
import type { Box, TextRun } from './findQuote'

type Props = {
  pdf: PDFDocumentProxy
  number: number
  width: number
  /** Boxes to highlight on this page (the quote of the fact in focus). */
  boxes: Box[]
  /** The page's text pieces in on-screen pixels, once it is rendered; used to find quotes. */
  onText: (number: number, runs: TextRun[]) => void
}

/** One PDF page drawn on a canvas at the given width, with the highlighted quote on top. */
export function PdfPage({ pdf, number, width, boxes, onText }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const boxRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    let task: RenderTask | null = null
    let cancelled = false
    void (async () => {
      const [pdfjs, page] = await Promise.all([loadPdfjs(), pdf.getPage(number)])
      const viewport = page.getViewport({ scale: width / page.getViewport({ scale: 1 }).width })
      const canvas = canvasRef.current
      if (cancelled || !canvas || !boxRef.current) return

      const dpr = window.devicePixelRatio || 1 // sharp on high-DPI screens
      canvas.width = Math.floor(viewport.width * dpr)
      canvas.height = Math.floor(viewport.height * dpr)
      boxRef.current.style.height = `${viewport.height}px`
      task = page.render({ canvas, viewport, transform: dpr === 1 ? undefined : [dpr, 0, 0, dpr, 0, 0] })
      await task.promise.catch(() => undefined) // cancelled when the width changes

      const content = await page.getTextContent()
      if (cancelled) return
      const runs: TextRun[] = []
      for (const item of content.items) {
        if (!('str' in item)) continue
        const t = pdfjs.Util.transform(viewport.transform, item.transform)
        const height = Math.hypot(t[2], t[3])
        runs.push({ str: item.str, hasEOL: item.hasEOL, left: t[4], top: t[5] - height, width: item.width * viewport.scale, height })
      }
      onText(number, runs)
    })()
    return () => {
      cancelled = true
      task?.cancel()
    }
  }, [pdf, number, width, onText])

  return (
    <div ref={boxRef} data-page={number} className="relative mx-auto bg-white shadow-md" style={{ width }}>
      <canvas ref={canvasRef} className="block h-full w-full" />
      {boxes.map((b, i) => (
        <span
          key={i}
          className="animate-flash pointer-events-none absolute rounded-sm bg-yellow-300/60 mix-blend-multiply ring-2 ring-brand/70"
          style={{ left: b.left - 2, top: b.top - 2, width: b.width + 4, height: b.height + 4 }}
        />
      ))}
    </div>
  )
}
