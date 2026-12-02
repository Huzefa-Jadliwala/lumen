import { BookOpen, ChevronUp, Network, Settings } from 'lucide-react'
import { useCallback, useRef, useState, type ReactNode } from 'react'
import { Link } from 'react-router'
import { useTheme, type ThemeChoice } from '../../hooks/useTheme'
import { cn } from '../../lib/cn'
import { paths } from '../../lib/paths'
import { SegmentedControl } from '../ui/SegmentedControl'
import { useDismiss } from '../ui/useDismiss'

const THEME_OPTIONS: { value: ThemeChoice; label: string }[] = [
  { value: 'light', label: 'Light' },
  { value: 'dark', label: 'Dark' },
  { value: 'system', label: 'System' },
]

/** The bottom of the sidebar: the architecture diagrams, the API docs and the theme. */
export function SettingsMenu({ collapsed, onNavigate }: { collapsed: boolean; onNavigate: () => void }) {
  const { choice, setChoice } = useTheme()
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)

  // Close on Escape or a click outside the menu.
  const close = useCallback(() => setOpen(false), [])
  useDismiss(open, close, ref)

  const go = () => {
    setOpen(false)
    onNavigate()
  }

  return (
    <div ref={ref} className="relative border-t border-line p-2">
      {open && (
        <div role="menu" className="absolute bottom-full left-2 z-40 mb-1 w-60 rounded-lg border border-line bg-panel p-1 text-sm shadow-xl">
          <MenuLink to={paths.architecture} icon={<Network size={15} />} label="Architecture" onClick={go} />
          <MenuLink to="/api/docs" icon={<BookOpen size={15} />} label="API docs" external />
          <div className="my-1 h-px bg-line" />
          <div className="flex items-center justify-between px-2 py-1.5">
            <span className="text-xs text-muted">Theme</span>
            <SegmentedControl label="Theme" value={choice} options={THEME_OPTIONS} onChange={setChoice} />
          </div>
        </div>
      )}

      <button
        onClick={() => setOpen(!open)}
        aria-haspopup="menu"
        aria-expanded={open}
        title={collapsed ? 'Settings' : undefined}
        className={cn('flex h-11 w-full items-center gap-2 rounded-md px-2 text-sm hover:bg-hover', collapsed && 'justify-center px-0')}
      >
        <Settings size={18} className="shrink-0 text-muted" />
        {!collapsed && (
          <>
            <span className="min-w-0 flex-1 truncate text-left font-medium">Settings</span>
            <ChevronUp size={16} className={cn('shrink-0 text-muted transition-transform', !open && 'rotate-180')} />
          </>
        )}
      </button>
    </div>
  )
}

/** One menu entry: a screen of the app, or (`external`) a page outside it, opened in a new tab. */
type LinkProps = { to: string; icon: ReactNode; label: string; onClick?: () => void; external?: boolean }

const MENU_LINK = 'flex items-center gap-2 rounded-md px-2 py-1.5 hover:bg-hover'

function MenuLink({ to, icon, label, onClick, external }: LinkProps) {
  const content = (
    <>
      <span className="text-muted">{icon}</span>
      {label}
    </>
  )
  if (external) {
    return (
      <a role="menuitem" href={to} onClick={onClick} target="_blank" rel="noreferrer" className={MENU_LINK}>
        {content}
      </a>
    )
  }
  return (
    <Link role="menuitem" to={to} onClick={onClick} className={MENU_LINK}>
      {content}
    </Link>
  )
}
