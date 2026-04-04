import { useState } from 'react'
import { Outlet, NavLink } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import {
  LayoutDashboard, CreditCard, PiggyBank, TrendingUp,
  Bot, LogOut, ChevronLeft, ChevronRight
} from 'lucide-react'
import robotImg from '../assets/robot.png'

const NAV = [
  { path: '/', icon: LayoutDashboard, label: 'Dashboard', end: true,   color: '#FF6B00', bg: '#FFF3E8' },
  { path: '/transactions', icon: CreditCard,   label: 'Tranzacții',    color: '#3B82F6', bg: '#EFF6FF' },
  { path: '/budget',       icon: PiggyBank,    label: 'Buget',         color: '#10B981', bg: '#ECFDF5' },
  { path: '/simulate',     icon: TrendingUp,   label: 'Simulări',      color: '#8B5CF6', bg: '#F5F3FF' },
  { path: '/coach',        icon: Bot,          label: 'AI Coach',      color: '#EC4899', bg: '#FDF2F8' },
]

export default function Layout() {
  const { user, logout } = useAuth()
  const [collapsed, setCollapsed] = useState(false)

  return (
    <div className="flex min-h-screen" style={{ background: 'linear-gradient(135deg, #F8FAFF 0%, #F0F4F8 100%)' }}>
      {/* Sidebar */}
      <aside
        style={{ width: collapsed ? 80 : 268, minWidth: collapsed ? 80 : 268 }}
        className="flex flex-col h-screen sticky top-0 transition-all duration-300 overflow-hidden"
      >
        {/* Sidebar background with subtle gradient */}
        <div className="absolute inset-0 bg-white border-r border-slate-200 shadow-sm" />
        <div className="absolute inset-0 opacity-50" style={{
          background: 'linear-gradient(180deg, rgba(255,107,0,0.03) 0%, rgba(139,92,246,0.03) 100%)'
        }} />

        <div className="relative flex flex-col h-full">
          {/* Logo */}
          <div className="px-5 pt-7 pb-5 flex items-center justify-between" style={{ minHeight: 92 }}>
            <div className={`flex items-center gap-3.5 ${collapsed ? 'justify-center w-full' : ''}`}>
              <img
                src={robotImg}
                alt="Paylo"
                className="shrink-0 rounded-2xl object-cover"
                style={{ width: collapsed ? 46 : 54, height: collapsed ? 46 : 54 }}
              />
              {!collapsed && (
                <div>
                  <h1 className="text-3xl font-extrabold tracking-tight leading-none">
                    <span className="text-primary">Pay</span>
                    <span className="text-slate-800">lo</span>
                  </h1>
                  <p className="text-xs text-dim font-semibold mt-0.5 tracking-wide">Financial Wellbeing</p>
                </div>
              )}
            </div>
            {!collapsed && (
              <button
                onClick={() => setCollapsed(true)}
                className="p-1.5 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition-all"
              >
                <ChevronLeft size={16} />
              </button>
            )}
          </div>

          {collapsed && (
            <div className="flex justify-center pb-2">
              <button
                onClick={() => setCollapsed(false)}
                className="p-1.5 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition-all"
              >
                <ChevronRight size={16} />
              </button>
            </div>
          )}

          {/* Section label */}
          {!collapsed && (
            <div className="px-5 mb-2">
              <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Navigare</p>
            </div>
          )}

          {/* Nav */}
          <nav className="flex-1 px-3 space-y-1 overflow-y-auto pb-4">
            {NAV.map(({ path, icon: Icon, label, end, color, bg }) => (
              <NavLink
                key={path}
                to={path}
                end={end}
                title={collapsed ? label : undefined}
                className={({ isActive }) =>
                  `flex items-center rounded-2xl text-sm font-semibold transition-all duration-200 group ${
                    collapsed ? 'justify-center px-0 py-3.5' : 'gap-3.5 px-4 py-3.5'
                  } ${
                    isActive ? 'shadow-sm' : 'hover:bg-slate-50'
                  }`
                }
                style={({ isActive }) => isActive
                  ? { background: bg, color }
                  : { color: '#64748B' }
                }
              >
                {({ isActive }) => (
                  <>
                    <div className={`flex items-center justify-center rounded-xl transition-all ${
                      collapsed ? 'w-10 h-10' : 'w-9 h-9'
                    }`}
                      style={isActive
                        ? { background: color, color: '#fff', boxShadow: `0 4px 12px ${color}40` }
                        : { background: '#F1F5F9', color: '#64748B' }
                      }
                    >
                      <Icon size={18} className="shrink-0" />
                    </div>
                    {!collapsed && (
                      <span className="whitespace-nowrap">{label}</span>
                    )}
                    {!collapsed && isActive && (
                      <div className="ml-auto w-1.5 h-1.5 rounded-full" style={{ background: color }} />
                    )}
                  </>
                )}
              </NavLink>
            ))}
          </nav>

          {/* Divider */}
          <div className="mx-4 h-px bg-slate-100 mb-3" />

          {/* User */}
          <div className="px-3 pb-5">
            {collapsed ? (
              <div className="flex flex-col items-center gap-2">
                <div className="w-10 h-10 rounded-full flex items-center justify-center text-white font-bold text-sm shadow-md"
                  style={{ background: 'linear-gradient(135deg, #FF6B00, #FF8533)' }}>
                  {user?.full_name?.[0] || 'A'}
                </div>
                <button onClick={logout} className="p-2 text-slate-400 hover:text-red-500 rounded-xl hover:bg-red-50 transition-all">
                  <LogOut size={16} />
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-3 px-3 py-3 rounded-2xl bg-slate-50 border border-slate-100">
                <div className="w-10 h-10 rounded-full flex items-center justify-center text-white font-bold text-sm shrink-0 shadow-md"
                  style={{ background: 'linear-gradient(135deg, #FF6B00, #FF8533)' }}>
                  {user?.full_name?.[0] || 'A'}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-bold text-slate-800 truncate">{user?.full_name || 'Alex Popescu'}</p>
                  <p className="text-xs text-dim truncate">{user?.email || 'demo@paylo.ro'}</p>
                </div>
                <button onClick={logout} className="p-1.5 text-slate-400 hover:text-red-500 rounded-lg hover:bg-red-50 transition-all">
                  <LogOut size={16} />
                </button>
              </div>
            )}
          </div>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 min-w-0 overflow-x-hidden flex justify-center">
        <div className="p-6 lg:p-8 w-full max-w-5xl">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
