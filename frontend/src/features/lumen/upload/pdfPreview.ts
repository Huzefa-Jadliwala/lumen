// Page 1 of a PDF as an image, rendered in the browser before anything is uploaded.
import { loadPdfjs } from '../../../lib/pdfjs'

export type PdfPreview = { pages: number; image: string }

const WIDTH = 360 // px; shown at about half that, so it stays sharp on high-DPI screens

export async function renderPdfPreview(file: File): Promise<PdfPreview> {
  const pdfjs = await loadPdfjs()

  const task = pdfjs.getDocument({ data: new Uint8Array(await file.arrayBuffer()) })
  const pdf = await task.promise
  try {
    const page = await pdf.getPage(1)
    const base = page.getViewport({ scale: 1 })
    const viewport = page.getViewport({ scale: WIDTH / base.width })
    const canvas = document.createElement('canvas')
    canvas.width = Math.ceil(viewport.width)
    canvas.height = Math.ceil(viewport.height)
    await page.render({ canvas, viewport }).promise
    return { pages: pdf.numPages, image: canvas.toDataURL('image/png') }
  } finally {
    void task.destroy() // frees the worker memory
  }
}
