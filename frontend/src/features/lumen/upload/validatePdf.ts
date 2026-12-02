// Checks a chosen file in the browser, so a wrong file fails at once, before any upload.

/** Same limit as the backend (MAX_PDF_MB in backend/lumen/config/settings.py). */
const MAX_PDF_MB = 15
const BYTES_PER_MB = 1024 * 1024
/** Every PDF file starts with these bytes. */
const PDF_MAGIC = '%PDF-'

/** Returns a message for the user, or null when the file looks like a PDF Lumen can take. */
export async function validatePdf(file: File): Promise<string | null> {
  if (file.size > MAX_PDF_MB * BYTES_PER_MB) return `${file.name} is ${(file.size / BYTES_PER_MB).toFixed(1)} MB; the limit is ${MAX_PDF_MB} MB.`
  // The first bytes decide, not the name or the browser's guess (the backend checks the same).
  const head = new TextDecoder().decode(await file.slice(0, PDF_MAGIC.length).arrayBuffer())
  if (head !== PDF_MAGIC) return `${file.name} is not a PDF.`
  return null
}
