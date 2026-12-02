// Finds a fact's quote in the text of a rendered PDF page and returns the boxes to highlight.
// Same idea as the backend's quote check (pipeline/quality.py): unify quotes, dashes and ligatures, join words
// split by a line-break hyphen, and ignore case. Spaces are ignored too: pdf.js splits a line into pieces that
// do not always carry the space between them.

/** One piece of text on the page, already in on-screen pixels (pdf.js calls it a text item). */
export type TextRun = { str: string; hasEOL: boolean; left: number; top: number; width: number; height: number }

export type Box = { left: number; top: number; width: number; height: number }

const SAME: Record<string, string> = { '’': "'", '‘': "'", '“': '"', '”': '"', '–': '-', '—': '-', '­': '' }

function normalise(c: string): string {
  const n = c.normalize('NFKC').toLowerCase()
  return SAME[n] ?? n
}

/** The boxes covering `quote` on this page, or null when it is not in the page's text (e.g. a scanned page). */
export function findQuote(runs: TextRun[], quote: string): Box[] | null {
  // The page text without spaces, and for every character which run and position it came from.
  let text = ''
  const owner: { run: number; at: number }[] = []
  runs.forEach((run, i) => {
    // "logis-" at the end of a line + "tics" on the next one = "logistics".
    const cut = run.hasEOL && run.str.endsWith('-') ? run.str.length - 1 : run.str.length
    for (let at = 0; at < cut; at++) {
      for (const ch of normalise(run.str[at])) {
        if (/\s/.test(ch)) continue
        text += ch
        owner.push({ run: i, at })
      }
    }
  })

  const needle = [...quote].map(normalise).join('').replace(/\s+/g, '')
  const start = needle ? text.indexOf(needle) : -1
  if (start < 0) return null

  // Per run, the first and last matched character: the box covers that part of the run's width.
  const spans = new Map<number, { from: number; to: number }>()
  for (const { run, at } of owner.slice(start, start + needle.length)) {
    const span = spans.get(run)
    spans.set(run, span ? { from: Math.min(span.from, at), to: Math.max(span.to, at) } : { from: at, to: at })
  }
  const boxes = [...spans].map(([i, { from, to }]) => {
    const run = runs[i]
    const charWidth = run.width / Math.max(1, run.str.length)
    return { left: run.left + from * charWidth, top: run.top, width: (to - from + 1) * charWidth, height: run.height }
  })
  return mergeLines(boxes)
}

/** One box per line instead of one per text piece: pieces on the same line (about the same top) become one. */
function mergeLines(boxes: Box[]): Box[] {
  const lines: Box[] = []
  for (const b of boxes) {
    const line = lines.find((l) => Math.abs(l.top - b.top) < b.height / 2)
    if (!line) {
      lines.push({ ...b })
      continue
    }
    const right = Math.max(line.left + line.width, b.left + b.width)
    const bottom = Math.max(line.top + line.height, b.top + b.height)
    line.left = Math.min(line.left, b.left)
    line.top = Math.min(line.top, b.top)
    line.width = right - line.left
    line.height = bottom - line.top
  }
  return lines
}
