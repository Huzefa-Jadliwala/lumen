import { PanelLeft } from 'lucide-react'
import { Link, useLocation } from 'react-router'
import { cn } from '../../lib/cn'
import { isLumenPath, paths } from '../../lib/paths'
import { Ml6Logo } from '../brand/Ml6Logo'
import { NavGroup, NavItem } from './NavGroup'
import { SettingsMenu } from './SettingsMenu'

// Sidebar: logo with collapse toggle on top,
// labelled groups in the middle, the settings menu pinned to the bottom.
// An agent's history lives in a right-hand drawer on its own pages (see AppLayout), not here.
type Props = {
  collapsed: boolean
  onToggleCollapsed: () => void
  mobileOpen: boolean
  onCloseMobile: () => void
}

export function Sidebar({ collapsed, onToggleCollapsed, mobileOpen, onCloseMobile }: Props) {
  const { pathname } = useLocation()
  // The phone overlay always shows labels.
  const mini = collapsed && !mobileOpen

  return (
    <>
      {mobileOpen && <div className="fixed inset-0 z-20 bg-black/40 md:hidden" onClick={onCloseMobile} aria-hidden />}
      <aside
        aria-label="Main navigation"
        className={cn(
          'fixed inset-y-0 left-0 z-30 flex flex-col border-r border-line bg-panel transition-[width,transform] duration-200 md:static md:translate-x-0',
          mobileOpen ? 'translate-x-0' : '-translate-x-full',
          mini ? 'w-14' : 'w-64',
        )}
      >
        <div className={cn('relative flex h-16 shrink-0 items-center justify-center', !mini && 'px-4')}>
          {mini ? (
            <button onClick={onToggleCollapsed} className="group relative grid h-9 w-9 place-items-center" aria-label="Expand menu" title="Expand menu">
              <Ml6Logo className="h-4 text-brand transition-opacity group-hover:opacity-0" />
              <PanelLeft size={18} className="absolute text-muted opacity-0 transition-opacity group-hover:opacity-100" />
            </button>
          ) : (
            <>
              <Link to={paths.lumen} onClick={onCloseMobile} aria-label="ML6 home">
                <Ml6Logo className="h-7 text-brand" />
              </Link>
              <button
                onClick={onToggleCollapsed}
                // Pinned to the right edge, so the logo stays centered in the sidebar.
                className="absolute right-3 hidden rounded-md p-1.5 text-muted hover:bg-hover hover:text-ink md:block"
                aria-label="Collapse menu"
                title="Collapse menu"
              >
                <PanelLeft size={18} />
              </button>
            </>
          )}
        </div>

        <nav className="flex-1 overflow-x-hidden overflow-y-auto px-2 py-1">
          <NavGroup label="Agents" collapsed={mini}>
            <NavItem to={paths.lumen} label="Lumen" active={isLumenPath(pathname)} collapsed={mini} onNavigate={onCloseMobile} />
          </NavGroup>
        </nav>

        <SettingsMenu collapsed={mini} onNavigate={onCloseMobile} />
      </aside>
    </>
  )
}
