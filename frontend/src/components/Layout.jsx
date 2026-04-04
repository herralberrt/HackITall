import { useState } from 'react'
import { Outlet, NavLink, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import {
  LayoutDashboard, CreditCard, PiggyBank, TrendingUp,
  Bot, LogOut, Sun, Moon
} from 'lucide-react'
import robotImg from '../assets/paylo-logo.png'

const NAV = [
  { path: '/', icon: LayoutDashboard, label: 'Dashboard', end: true },
  { path: '/transactions', icon: CreditCard,   label: 'Tranzacții' },
  { path: '/budget',       icon: PiggyBank,    label: 'Buget' },
  { path: '/simulate',     icon: TrendingUp,   label: 'Simulări' },
  { path: '/coach',        icon: Bot,          label: 'AI Coach' },
]

const SIDEBAR_W = 64

export default function Layout() {
  const { user, logout } = useAuth()
  const [expanded, setExpanded] = useState(false)
  const [dark, setDark] = useState(() => document.documentElement.classList.contains('dark'))
  const location = useLocation()

  const toggleTheme = () => {
    const next = !dark
    setDark(next)
    document.documentElement.classList.toggle('dark', next)
    localStorage.setItem('paylo-theme', next ? 'dark' : 'light')
  }

  return (
    <div className="flex min-h-screen" style={{ background: 'var(--background)' }}>
      {/* Sidebar — fixed width spacer so main content never shifts */}
      <div style={{ width: SIDEBAR_W, minWidth: SIDEBAR_W, flexShrink: 0 }} />

      {/* Actual sidebar — positioned fixed so expanding overlays instead of pushing */}
      <aside
        className="fixed top-0 left-0 h-screen z-50 transition-all duration-200 ease-out"
        style={{
          width: expanded ? 220 : SIDEBAR_W,
          background: 'var(--sidebar-bg)',
          borderRight: '1px solid var(--border)',
        }}
        onMouseEnter={() => setExpanded(true)}
        onMouseLeave={() => setExpanded(false)}
      >
        <div className="flex flex-col h-full">
          {/* Logo — always centered in 64px zone */}
          <div className="flex items-center h-16 overflow-hidden">
            <div className="flex items-center justify-center shrink-0" style={{ width: SIDEBAR_W }}>
              <img
                src={robotImg}
                alt="Paylo"
                className="w-12 h-12 rounded-xl object-cover"
              />
            </div>
            {expanded && (
              <div className="whitespace-nowrap overflow-hidden">
                <h1 className="text-lg font-extrabold tracking-tight leading-none">
                  <span style={{ color: 'var(--primary)' }}>Pay</span>
                  <span style={{ color: 'var(--foreground)' }}>lo</span>
                </h1>
              </div>
            )}
          </div>

          {/* Nav */}
          <nav className="flex-1 mt-2 space-y-1 overflow-hidden">
            {NAV.map(({ path, icon: Icon, label, end }) => {
              const isActive = end
                ? location.pathname === path
                : location.pathname.startsWith(path)
              return (
                <NavLink
                  key={path}
                  to={path}
                  end={end}
                  title={!expanded ? label : undefined}
                  className="flex items-center h-11 transition-all duration-150 overflow-hidden"
                  style={{
                    ...(isActive
                      ? { background: 'var(--accent)', color: 'var(--primary)', fontWeight: 600 }
                      : { color: 'var(--muted-foreground)' }
                    ),
                    borderRadius: expanded ? '0 12px 12px 0' : '0',
                    marginRight: expanded ? 8 : 0,
                  }}
                >
                  <div className="flex items-center justify-center shrink-0" style={{ width: SIDEBAR_W }}>
                    <Icon size={20} />
                  </div>
                  {expanded && (
                    <span className="text-sm whitespace-nowrap overflow-hidden">{label}</span>
                  )}
                </NavLink>
              )
            })}
          </nav>

          {/* Bottom */}
          <div className="pb-4 space-y-1">
            {/* Theme toggle */}
            <button
              onClick={toggleTheme}
              title={dark ? 'Light Mode' : 'Dark Mode'}
              className="flex items-center h-11 w-full transition-all duration-150"
              style={{ color: 'var(--muted-foreground)' }}
            >
              <div className="flex items-center justify-center shrink-0" style={{ width: SIDEBAR_W }}>
                {dark ? <Sun size={20} /> : <Moon size={20} />}
              </div>
              {expanded && <span className="text-sm whitespace-nowrap">{dark ? 'Light Mode' : 'Dark Mode'}</span>}
            </button>

            {/* User */}
            <div className="flex items-center h-12 overflow-hidden">
              <div className="flex items-center justify-center shrink-0" style={{ width: SIDEBAR_W }}>
                <div className="w-8 h-8 rounded-full flex items-center justify-center text-white text-xs font-bold"
                  style={{ background: 'var(--primary)' }}>
                  {user?.full_name?.[0] || 'A'}
                </div>
              </div>
              {expanded && (
                <>
                  <div className="flex-1 min-w-0 overflow-hidden">
                    <p className="text-sm font-semibold truncate" style={{ color: 'var(--foreground)' }}>
                      {user?.full_name || 'Alex Popescu'}
                    </p>
                    <p className="text-[10px] truncate" style={{ color: 'var(--muted-foreground)' }}>
                      {user?.email || 'demo@paylo.ro'}
                    </p>
                  </div>
                  <button onClick={logout} className="p-1.5 mr-3 rounded-lg transition-all hover:opacity-60 shrink-0"
                    style={{ color: 'var(--muted-foreground)' }}>
                    <LogOut size={16} />
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      </aside>

      {/* Main content — always takes full remaining width, never shifts */}
      <main className="flex-1 min-w-0 overflow-x-hidden flex justify-center">
        <div className="p-6 lg:p-10 w-full max-w-5xl">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
