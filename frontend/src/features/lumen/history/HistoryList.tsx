import { Link } from 'react-router'
import { useLibrary } from '../../../hooks/useLibrary'
import { cn } from '../../../lib/cn'
import { formatTime } from '../../../lib/format'
import { paths } from '../../../lib/paths'

type Props = {
  /** The article that is open now, highlighted in the list. */
  activeId?: string
  onNavigate?: () => void
}

/** Lumen's past articles, newest first. Shown in the history drawer. */
export function HistoryList({ activeId, onNavigate }: Props) {
  const { history } = useLibrary()

  if (history.length === 0) {
    return <p className="px-2 py-1 text-xs text-muted">No articles yet. Generated articles appear here.</p>
  }

  return (
    <ul className="space-y-0.5">
      {history.map((a) => {
        const active = a.article_id === activeId
        return (
          <li key={a.article_id}>
            <Link
              to={paths.article(a.article_id)}
              onClick={onNavigate}
              title={a.prompt}
              aria-current={active ? 'page' : undefined}
              className={cn('block rounded-md px-2 py-2 transition', active ? 'bg-hover' : 'hover:bg-hover')}
            >
              <span className="flex items-center gap-2">
                <span className={cn('min-w-0 flex-1 truncate text-sm', active ? 'font-medium text-ink' : 'text-ink/80')}>{a.headline}</span>
                <span
                  aria-label={a.passed ? 'Passed' : 'Needs review'}
                  className={cn('h-1.5 w-1.5 shrink-0 rounded-full', a.passed ? 'bg-ok' : 'bg-warn')}
                />
              </span>
              <span className="mt-0.5 block truncate font-mono text-[11px] text-muted">
                {a.sender_company} → {a.receiver_company} · {formatTime(a.created_at)}
              </span>
            </Link>
          </li>
        )
      })}
    </ul>
  )
}
