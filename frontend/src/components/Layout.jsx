import { useState } from 'react'
import { Outlet, NavLink } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import {
  LayoutDashboard, CreditCard, PiggyBank, TrendingUp,
  Bot, LogOut, ChevronLeft, ChevronRight, Flame
} from 'lucide-react'

const NAV = [
  { path: '/', icon: LayoutDashboard, label: 'Dashboard', end: true },
  { path: '/transactions', icon: CreditCard, label: 'Tranzacții' },
  { path: '/budget', icon: PiggyBank, label: 'Buget' },
  { path: '/simulate', icon: TrendingUp, label: 'Simulări' },
  { path: '/coach', icon: Bot, label: 'AI Coach' },
]

export default function Layout() {
  const { user, logout } = useAuth()
  const [collapsed, setCollapsed] = useState(false)

  return (
    <div className="flex min-h-screen" style={{ background: '#F0F4F8' }}>
      {/* Sidebar — static flex child, not fixed */}
      <aside
        style={{ width: collapsed ? 72 : 256, minWidth: collapsed ? 72 : 256 }}
        className="bg-white border-r border-edge flex flex-col h-screen sticky top-0 transition-all duration-300 overflow-hidden shadow-sm"
      >
        {/* Logo + Toggle */}
        <div className="px-4 py-5 border-b border-edge flex items-center justify-between" style={{ minHeight: 68 }}>
          <div className={`flex items-center gap-2 ${collapsed ? 'justify-center w-full' : ''}`}>
            <div className="w-9 h-9 rounded-xl bg-primary flex items-center justify-center shrink-0 pulse-glow">
              <Flame size={20} className="text-white" />
            </div>
            {!collapsed && (
              <h1 className="text-xl font-bold tracking-tight whitespace-nowrap">
                <span className="text-primary">Pay</span>
                <span className="text-slate-800">lo</span>
              </h1>
            )}
          </div>
          {!collapsed && (
            <button
              onClick={() => setCollapsed(true)}
              className="p-1.5 text-dim hover:text-slate-800 hover:bg-slate-100 rounded-lg transition-all"
            >
              <ChevronLeft size={18} />
            </button>
          )}
        </div>

        {collapsed && (
          <div className="flex justify-center py-2">
            <button
              onClick={() => setCollapsed(false)}
              className="p-1.5 text-dim hover:text-slate-800 hover:bg-slate-100 rounded-lg transition-all"
            >
              <ChevronRight size={18} />
            </button>
          </div>
        )}

        {/* Nav */}
        <nav className="flex-1 px-2 py-3 space-y-1 overflow-y-auto">
          {NAV.map(({ path, icon: Icon, label, end }) => (
            <NavLink
              key={path}
              to={path}
              end={end}
              title={collapsed ? label : undefined}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl text-sm font-medium transition-all duration-200 ${
                  collapsed ? 'justify-center px-0 py-3' : 'px-4 py-3'
                } ${
                  isActive
                    ? 'bg-orange-50 text-primary shadow-sm border border-orange-100'
                    : 'text-dim hover:text-slate-800 hover:bg-slate-50'
                }`
              }
            >
              <Icon size={20} className="shrink-0" />
              {!collapsed && <span className="whitespace-nowrap">{label}</span>}
            </NavLink>
          ))}
        </nav>

        {/* User */}
        <div className="px-2 py-4 border-t border-edge">
          {collapsed ? (
            <div className="flex flex-col items-center gap-2">
              <div className="w-9 h-9 rounded-full bg-orange-100 flex items-center justify-center text-primary font-bold text-sm">
                {user?.full_name?.[0] || 'A'}
              </div>
              <button onClick={logout} className="p-2 text-dim hover:text-danger rounded-lg hover:bg-red-50 transition-all">
                <LogOut size={16} />
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-3 px-3 py-3 rounded-xl hover:bg-slate-50 transition-colors">
              <div className="w-9 h-9 rounded-full bg-orange-100 flex items-center justify-center text-primary font-bold text-sm shrink-0">
                {user?.full_name?.[0] || 'A'}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-semibold text-slate-800 truncate">{user?.full_name || 'Alex Popescu'}</p>
                <p className="text-xs text-dim truncate">{user?.email || 'demo@paylo.ro'}</p>
              </div>
              <button onClick={logout} className="p-2 text-dim hover:text-danger rounded-lg hover:bg-red-50 transition-all">
                <LogOut size={16} />
              </button>
            </div>
          )}
        </div>
      </aside>

      {/* Main content — takes remaining space naturally */}
      <main className="flex-1 min-w-0 overflow-x-hidden">
        <div className="p-6 lg:p-8 max-w-7xl mx-auto">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
