import { Navigate, Outlet, Route, Routes, useMatch, useLocation, useParams } from 'react-router'
import { AppLayout, type DrawerSpec } from './components/layout/AppLayout'
import type { Crumb } from './components/layout/PageHeader'
import { ArchitecturePage } from './features/architecture/ArchitecturePage'
import { ArticlePage } from './features/lumen/article/ArticlePage'
import { HistoryList } from './features/lumen/history/HistoryList'
import { PairPage } from './features/lumen/pair/PairPage'
import { UploadPage } from './features/lumen/upload/UploadPage'
import { useLibrary } from './hooks/useLibrary'
import { isLumenPath, PATTERNS, paths, type PairStep } from './lib/paths'

/** Every screen and its URL. Unknown URLs go to the start screen. */
export default function App() {
  return (
    <Routes>
      <Route element={<Shell />}>
        <Route path={PATTERNS.lumen} element={<UploadPage />} />
        <Route path={PATTERNS.pair} element={<PairRoute />} />
        <Route path={PATTERNS.article} element={<ArticleRoute />} />
        <Route path={PATTERNS.architecture} element={<ArchitecturePage />} />
        <Route path="*" element={<Navigate to={paths.lumen} replace />} />
      </Route>
    </Routes>
  )
}

/** Steps 2 and 3. One route for both, so switching step keeps the loaded pair and the typed angle;
 * `key` starts fresh for another pair. */
function PairRoute() {
  const { id = '', step } = useParams()
  if (step !== 'facts' && step !== 'ideas') return <Navigate to={paths.ideas(id)} replace />
  return <PairPage key={id} id={id} step={step} />
}

/** Step 4. `key` starts fresh for another article. */
function ArticleRoute() {
  const { id = '' } = useParams()
  return <ArticlePage key={id} id={id} />
}

/** The frame around every screen: sidebar, breadcrumb and, on Lumen's screens, the history drawer. */
function Shell() {
  const { pathname } = useLocation()
  const article = useMatch(PATTERNS.article)
  const drawer: DrawerSpec | undefined = isLumenPath(pathname)
    ? { title: 'History', render: (onNavigate) => <HistoryList activeId={article?.params.id} onNavigate={onNavigate} /> }
    : undefined
  return (
    <AppLayout crumbs={useCrumbs()} drawer={drawer}>
      <Outlet />
    </AppLayout>
  )
}

/** The breadcrumb in the page header; the titles come from the loaded history and saved pairs. */
function useCrumbs(): Crumb[] {
  const { history, contexts } = useLibrary()
  const pair = useMatch(PATTERNS.pair)
  const article = useMatch(PATTERNS.article)
  const architecture = useMatch(PATTERNS.architecture)

  const lumen: Crumb[] = [{ label: 'Agents' }, { label: 'Lumen', to: paths.lumen }]
  if (architecture) return [{ label: 'Settings' }, { label: 'Architecture' }]
  if (article) {
    const headline = history.find((a) => a.article_id === article.params.id)?.headline
    return [...lumen, { label: headline ?? 'Article' }]
  }
  if (pair) {
    const id = pair.params.id ?? ''
    const saved = contexts.find((c) => c.context_id === id)
    const step = pair.params.step as PairStep
    return [
      ...lumen,
      { label: saved ? `${saved.sender.company} → ${saved.receiver.company}` : 'PDFs', to: paths.ideas(id) },
      { label: step === 'facts' ? 'Review facts' : 'Pick an idea' },
    ]
  }
  return lumen
}
