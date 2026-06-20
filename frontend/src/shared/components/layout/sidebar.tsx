import { NavLink } from 'react-router-dom'
import { cn } from '@/lib/utils'
import {
  LayoutDashboard,
  GraduationCap,
  BookOpen,
  Users,
  type LucideIcon,
  X,
} from 'lucide-react'
import { Button } from '@/shared/components/ui/button'

interface NavItem {
  label: string
  path: string
  icon: LucideIcon
  permisos?: string[] // future: filter by permissions
}

const navItems: NavItem[] = [
  { label: 'Dashboard', path: '/', icon: LayoutDashboard },
  { label: 'Carreras', path: '/admin/carreras', icon: GraduationCap },
  { label: 'Materias', path: '/admin/materias', icon: BookOpen },
  { label: 'Usuarios', path: '/admin/usuarios', icon: Users },
]

interface SidebarProps {
  open: boolean
  onClose: () => void
}

export function Sidebar({ open, onClose }: SidebarProps) {
  return (
    <>
      {/* Mobile overlay */}
      {open && (
        <div
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={onClose}
        />
      )}

      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-50 flex w-64 flex-col bg-sidebar text-sidebar-foreground transition-transform lg:static lg:translate-x-0',
          open ? 'translate-x-0' : '-translate-x-full',
        )}
      >
        {/* Header */}
        <div className="flex h-14 items-center justify-between border-b border-white/10 px-4">
          <span className="text-lg font-semibold tracking-tight">
            activia-trace
          </span>
          <Button
            variant="ghost"
            size="icon"
            className="text-sidebar-foreground hover:bg-sidebar-hover lg:hidden"
            onClick={onClose}
          >
            <X className="h-5 w-5" />
          </Button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 space-y-1 overflow-y-auto p-3">
          {navItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === '/'}
              onClick={onClose}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-sidebar-hover text-sidebar-foreground'
                    : 'text-sidebar-foreground/60 hover:bg-sidebar-hover hover:text-sidebar-foreground',
                )
              }
            >
              <item.icon className="h-5 w-5" />
              {item.label}
            </NavLink>
          ))}
        </nav>

        {/* Footer */}
        <div className="border-t border-white/10 p-3">
          <p className="text-xs text-sidebar-foreground/40">
            v0.1.0 — Active Trace
          </p>
        </div>
      </aside>
    </>
  )
}
