import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { LibraryContext } from '../hooks/useLibrary'
import { api } from '../lib/api'
import type { ArticleSummary, ContextSummary } from '../lib/types'

/** Loads the article history and saved PDF pairs once at start; screens call `refresh()` after a change. */
export function LibraryProvider({ children }: { children: ReactNode }) {
  const [history, setHistory] = useState<ArticleSummary[]>([])
  const [contexts, setContexts] = useState<ContextSummary[]>([])

  const refresh = useCallback(async () => {
    await Promise.all([
      // A failed load shows empty lists; the screens still work.
      api.articles.list().then(setHistory).catch(() => setHistory([])),
      api.contexts.list().then(setContexts).catch(() => setContexts([])),
    ])
  }, [])

  useEffect(() => {
    void refresh()
  }, [refresh])

  const value = useMemo(
    () => ({ history, contexts, refresh }),
    [history, contexts, refresh],
  )

  return <LibraryContext.Provider value={value}>{children}</LibraryContext.Provider>
}
