import { ChevronRight, Menu } from 'lucide-react'
import { Fragment, type ReactNode } from 'react'
import { Link } from 'react-router'

export type Crumb = { label: string; to?: string }

/** Slim header on top of every page: phone menu button, breadcrumb, page actions. */
export function PageHeader({ crumbs, actions, onOpenMenu }: { crumbs: Crumb[]; actions?: ReactNode; onOpenMenu: () => void }) {
  return (
    <header className="sticky top-0 z-10 flex h-14 shrink-0 items-center gap-2 border-b border-line bg-bg/90 px-4 backdrop-blur">
      <button onClick={onOpenMenu} className="rounded-md p-1.5 text-muted hover:bg-hover md:hidden" aria-label="Open menu">
        <Menu size={18} />
      </button>
      <nav aria-label="Breadcrumb" className="flex min-w-0 items-center gap-1.5 text-sm">
        {crumbs.map((c, i) => (
          <Fragment key={`${c.label}-${i}`}>
            {i > 0 && <ChevronRight size={14} className="shrink-0 text-muted" />}
            {c.to && i < crumbs.length - 1 ? (
              <Link to={c.to} className="truncate text-muted hover:text-ink">
                {c.label}
              </Link>
            ) : (
              <span className={i === crumbs.length - 1 ? 'truncate font-medium' : 'truncate text-muted'}>{c.label}</span>
            )}
          </Fragment>
        ))}
      </nav>
      {actions && <div className="ml-auto flex items-center gap-2">{actions}</div>}
    </header>
  )
}
