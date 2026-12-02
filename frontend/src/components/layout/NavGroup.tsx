import type { ReactNode } from 'react'
import { Link } from 'react-router'
import { cn } from '../../lib/cn'

/** A labelled group of links in the sidebar (e.g. "Agents"); the label hides when the sidebar is collapsed. */
export function NavGroup({ label, collapsed, children }: { label: string; collapsed: boolean; children: ReactNode }) {
  return (
    <div className="mb-4">
      {!collapsed && <h2 className="mb-1 px-2 font-mono text-[11px] uppercase tracking-wider text-muted">{label}</h2>}
      <ul className="space-y-0.5">{children}</ul>
    </div>
  )
}

type ItemProps = {
  to: string
  /** Optional; without one, the collapsed menu shows the label's first letter. */
  icon?: ReactNode
  label: string
  active: boolean
  collapsed: boolean
  onNavigate?: () => void
}

/** One sidebar link; collapsed, it shows only the icon (or first letter) with the label as tooltip. */
export function NavItem({ to, icon, label, active, collapsed, onNavigate }: ItemProps) {
  return (
    <li>
      <Link
        to={to}
        onClick={onNavigate}
        title={collapsed ? label : undefined}
        aria-current={active ? 'page' : undefined}
        className={cn(
          'flex h-8 items-center gap-2 rounded-md px-2 text-sm transition',
          collapsed && 'justify-center',
          active ? 'bg-hover font-medium text-ink' : 'text-ink/80 hover:bg-hover hover:text-ink',
        )}
      >
        {icon ? (
          <span className={cn('shrink-0', active ? 'text-brand' : 'text-muted')}>{icon}</span>
        ) : (
          collapsed && (
            <span aria-hidden className={cn('font-mono text-sm font-bold', active ? 'text-brand' : 'text-muted')}>
              {label.charAt(0)}
            </span>
          )
        )}
        {!collapsed && <span className="min-w-0 flex-1 truncate">{label}</span>}
      </Link>
    </li>
  )
}
