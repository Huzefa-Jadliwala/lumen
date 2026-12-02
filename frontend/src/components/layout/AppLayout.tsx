import { PanelRight } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { cn } from '../../lib/cn'
import { PageHeader, type Crumb } from './PageHeader'
import { RightDrawer } from './RightDrawer'
import { Sidebar } from './Sidebar'

/** localStorage key that remembers a collapsed sidebar. */
const COLLAPSE_KEY = 'lumen.sidebarCollapsed'
/** Tailwind's `md` breakpoint: from here on the sidebar and drawer sit next to the page instead of over it. */
const DESKTOP = '(min-width: 768px)'

/** A right-hand panel a page can ask for. `render` gets a callback that closes the drawer on a phone after a click. */
export type DrawerSpec = { title: string; render: (onNavigate: () => void) => ReactNode }

function isDesktop(): boolean {
  return typeof window !== 'undefined' && window.matchMedia(DESKTOP).matches
}

// Storage can be blocked (private mode, strict settings); the flag then simply is not remembered.
function readFlag(key: string, fallback: boolean): boolean {
  try {
    const value = localStorage.getItem(key)
    return value === null ? fallback : value === '1'
  } catch {
    return fallback
  }
}

function writeFlag(key: string, value: boolean): void {
  try {
    localStorage.setItem(key, value ? '1' : '0')
  } catch {
    /* not remembered */
  }
}

type Props = { crumbs: Crumb[]; drawer?: DrawerSpec; children: ReactNode }

/** The page frame: sidebar on the left, header with breadcrumb on top, optional history drawer on the right. */
export function AppLayout({ crumbs, drawer, children }: Props) {
  const [collapsed, setCollapsed] = useState(() => readFlag(COLLAPSE_KEY, false))
  const [mobileOpen, setMobileOpen] = useState(false)
  // The history drawer opens only on demand: closed on every start.
  const [drawerOpen, setDrawerOpen] = useState(false)

  const toggleCollapsed = () => {
    setCollapsed(!collapsed)
    writeFlag(COLLAPSE_KEY, !collapsed)
  }

  const closeDrawerOnPhone = () => {
    if (!isDesktop()) setDrawerOpen(false)
  }

  const drawerToggle = drawer && (
    <button
      onClick={() => setDrawerOpen(!drawerOpen)}
      aria-pressed={drawerOpen}
      title={drawerOpen ? `Hide ${drawer.title.toLowerCase()}` : `Show ${drawer.title.toLowerCase()}`}
      className={cn(
        'flex items-center gap-1.5 rounded-md px-2 py-1.5 text-sm transition',
        drawerOpen ? 'bg-hover text-ink' : 'text-muted hover:bg-hover hover:text-ink',
      )}
    >
      <PanelRight size={16} />
      <span className="hidden sm:inline">{drawer.title}</span>
    </button>
  )

  return (
    <div className="flex h-full">
      <Sidebar
        collapsed={collapsed}
        onToggleCollapsed={toggleCollapsed}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />
      <div className="flex min-w-0 flex-1 flex-col">
        <PageHeader crumbs={crumbs} actions={drawerToggle} onOpenMenu={() => setMobileOpen(true)} />
        <main className="min-h-0 flex-1 overflow-y-auto px-4 py-6 sm:px-8">{children}</main>
      </div>
      {/* Outside the page column, so it runs the full height like the left sidebar. */}
      {drawer && (
        <RightDrawer title={drawer.title} open={drawerOpen} onClose={() => setDrawerOpen(false)}>
          {drawer.render(closeDrawerOnPhone)}
        </RightDrawer>
      )}
    </div>
  )
}
