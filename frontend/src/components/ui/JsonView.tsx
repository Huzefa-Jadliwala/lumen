// Pretty-printed JSON with colours (keys, text, numbers) and a copy button in the corner.
import type { ReactNode } from 'react'
import { CopyButton } from './CopyButton'

// One JSON token: a string (a key when a colon follows), a number, or true / false / null.
const TOKEN = /("(?:\\.|[^"\\])*")(\s*:)?|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|\b(?:true|false|null)\b/g

/** The JSON text split into coloured pieces. Plain React text, so nothing in the JSON is ever run as HTML. */
function highlight(json: string): ReactNode[] {
  const parts: ReactNode[] = []
  let last = 0
  for (const match of json.matchAll(TOKEN)) {
    const start = match.index
    if (start > last) parts.push(json.slice(last, start)) // brackets, commas, spaces
    const [token, string, colon] = match
    if (string && colon) {
      parts.push(
        <span key={start} className="text-brand">
          {string}
        </span>,
        colon,
      )
    } else {
      parts.push(
        <span key={start} className={string ? 'text-ink' : 'text-receiver'}>
          {token}
        </span>,
      )
    }
    last = start + token.length
  }
  parts.push(json.slice(last))
  return parts
}

export function JsonView({ value }: { value: unknown }) {
  const json = JSON.stringify(value, null, 2)
  return (
    <div className="relative">
      <CopyButton text={json} label="Copy JSON" className="absolute top-3 right-3" />
      <pre className="p-5 pr-32 font-mono text-xs leading-relaxed break-words whitespace-pre-wrap text-muted">{highlight(json)}</pre>
    </div>
  )
}
