// Every URL of the app in one place. React Router (App.tsx) matches the patterns; links and navigate() use the builders.

/** The two steps on one saved PDF pair: review what was read, then pick an idea and write. */
export type PairStep = 'facts' | 'ideas'

/** Route patterns, as React Router reads them (`:id` is a parameter). */
export const PATTERNS = {
  lumen: '/agents/lumen',
  pair: '/agents/lumen/pdfs/:id/:step',
  article: '/articles/:id',
  architecture: '/architecture',
}

/** Links to one screen. */
export const paths = {
  /** Step 1: upload a new PDF pair. */
  lumen: PATTERNS.lumen,
  /** Step 2: review the facts read from one PDF pair, next to the PDFs. */
  facts: (contextId: string) => `/agents/lumen/pdfs/${contextId}/facts`,
  /** Step 3: pick an article idea (or write an angle) for one PDF pair. */
  ideas: (contextId: string) => `/agents/lumen/pdfs/${contextId}/ideas`,
  /** Step 4: one article with its evidence. */
  article: (id: string) => `/articles/${id}`,
  architecture: PATTERNS.architecture,
}

/** The Lumen agent's screens (steps 1-4): they get the history drawer and mark "Lumen" active in the sidebar. */
export function isLumenPath(pathname: string): boolean {
  return pathname.startsWith(PATTERNS.lumen) || pathname.startsWith('/articles/')
}
