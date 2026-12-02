// The library: everything saved (article history and saved PDF pairs). Provided by providers/LibraryProvider.tsx.
import { createContext, useContext } from 'react'
import type { ArticleSummary, ContextSummary } from '../lib/types'

/** App-wide data that several screens share: article history and saved PDF pairs. */
export type LibraryState = {
  history: ArticleSummary[]
  /** Saved sender + receiver pairs (newest first); any of them can be opened to write more articles. */
  contexts: ContextSummary[]
  /** Reload history and saved PDFs, e.g. after an upload or an article. */
  refresh: () => Promise<void>
}

export const LibraryContext = createContext<LibraryState | null>(null)

export function useLibrary(): LibraryState {
  const value = useContext(LibraryContext)
  if (!value) throw new Error('useLibrary must be used inside <LibraryProvider>')
  return value
}
