import { useState, useEffect } from 'react'
import { useAuth } from '../context/AuthContext'
import api from '../services/api'
import {
  Flame, TrendingDown, TrendingUp, Wallet, AlertTriangle,
  Clock, Check, X as XIcon, Zap, ShieldCheck
} from 'lucide-react'
import {
  PieChart, Pie, Cell, ResponsiveContainer, Tooltip,
  AreaChart, Area, XAxis, YAxis, CartesianGrid
} from 'recharts'

const CAT_COLORS = {
  food: '#FF6B00', rent: '#8B5CF6', transport: '#3B82F6',
  entertainment: '#EC4899', health: '#10B981', shopping: '#F59E0B',
  utilities: '#6366F1', savings: '#22D3EE', other: '#6C7080',
}

const CAT_LABELS = {
  food: 'Mâncare', rent: 'Chirie', transport: 'Transport',
  entertainment: 'Divertisment', health: 'Sănătate', shopping: 'Cumpărături',
  utilities: 'Utilități', savings: 'Economii', other: 'Altele',
}

function WellbeingGauge({ score, color }) {
  const R = 72, C = 2 * Math.PI * R
  const offset = C * (1 - Math.min(score, 100) / 100)

  return (
    <div className="relative w-44 h-44 mx-auto">
      <svg viewBox="0 0 160 160" className="w-full h-full -rotate-90">
        <circle cx="80" cy="80" r={R} fill="none" stroke="rgba(255,255,255,0.04)" strokeWidth="10" />
        <circle
          cx="80" cy="80" r={R} fill="none" stroke={color} strokeWidth="10"
          strokeDasharray={C} strokeDashoffset={offset} strokeLinecap="round"
          className="gauge-ring" style={{ '--circumference': C, '--offset': offset }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-4xl font-bold text-white">{Math.round(score)}</span>
        <span className="text-xs text-dim mt-1">/ 100</span>
      </div>
    </div>
  )
}

function StatCard({ icon: Icon, label, value, sub, color, delay = 0 }) {
  return (
    <div className="glass-card animate-fade-up" style={{ animationDelay: `${delay}ms` }}>
      <div className="flex items-start justify-between mb-3">
        <div className={`w-10 h-10 rounded-xl flex items-center justify-center`} style={{ background: `${color}20` }}>
          <Icon size={20} style={{ color }} />
        </div>
      </div>
      <p className="text-2xl font-bold text-white">{value}</p>
      <p className="text-sm text-dim mt-1">{label}</p>
      {sub && <p className="text-xs mt-2" style={{ color }}>{sub}</p>}
    </div>
  )
}

export default function Home() {
  const { user } = useAuth()
  const [wellbeing, setWellbeing] = useState(null)
  const [streak, setStreak] = useState(null)
  const [summary, setSummary] = useState(null)
  const [history, setHistory] = useState([])
  const [triggers, setTriggers] = useState([])
  const [pending, setPending] = useState([])
  const [transactions, setTransactions] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    try {
      const [wb, st, sm, hi, tr, pd, tx] = await Promise.all([
        api.get('/wellbeing/score'),
        api.get('/habits/'),
        api.get('/transactions/summary'),
        api.get('/wellbeing/history'),
        api.get('/wellbeing/triggers'),
        api.get('/transactions/pending'),
        api.get('/transactions/?limit=5'),
      ])
      setWellbeing(wb.data)
      setStreak(st.data)
      setSummary(sm.data)
      setHistory(hi.data)
      setTriggers(tr.data)
      setPending(pd.data)
      setTransactions(tx.data)
    } catch (err) {
      console.error('Failed to load dashboard:', err)
    } finally {
      setLoading(false)
    }
  }

  const handlePending = async (id, confirm) => {
    try {
      await api.post(`/transactions/${id}/confirm?confirm=${confirm}`)
      setPending(pending.filter(p => p.id !== id))
      loadData()
    } catch (err) {
      console.error(err)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="w-10 h-10 border-3 border-primary border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  const pieData = summary?.by_category
    ? Object.entries(summary.by_category).map(([key, val]) => ({
        name: CAT_LABELS[key] || key, value: Math.round(val), color: CAT_COLORS[key] || '#6C7080'
      }))
    : []

  const budgetPct = summary ? Math.round((summary.total_spent / summary.monthly_budget) * 100) : 0

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="animate-fade-up">
        <h1 className="text-2xl font-bold text-white">
          Bine ai revenit, {user?.full_name?.split(' ')[0] || 'Alex'}! 👋
        </h1>
        <p className="text-dim mt-1">
          {new Date().toLocaleDateString('ro-RO', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}
        </p>
      </div>

      {/* Pending Transactions (24h Enforcer) */}
      {pending.length > 0 && (
        <div className="glass-card animate-fade-up border-warning/30" style={{ animationDelay: '50ms' }}>
          <div className="flex items-center gap-2 mb-4">
            <Clock size={20} className="text-warning" />
            <h3 className="font-semibold text-warning">24h Enforcer — Cheltuieli în așteptare</h3>
          </div>
          <p className="text-sm text-dim mb-4">
            Aceste cheltuieli au fost amânate 24h. Încă le vrei?
          </p>
          <div className="space-y-3">
            {pending.map(tx => (
              <div key={tx.id} className="flex items-center justify-between bg-surface-hover/50 rounded-xl px-4 py-3">
                <div>
                  <p className="font-medium text-white">{tx.description}</p>
                  <p className="text-sm text-dim">{tx.amount} RON · {CAT_LABELS[tx.category] || tx.category}</p>
                </div>
                <div className="flex gap-2">
                  <button onClick={() => handlePending(tx.id, true)}
                    className="p-2 bg-success/10 text-success rounded-lg hover:bg-success/20 transition-all" title="Confirmă">
                    <Check size={18} />
                  </button>
                  <button onClick={() => handlePending(tx.id, false)}
                    className="p-2 bg-danger/10 text-danger rounded-lg hover:bg-danger/20 transition-all" title="Renunță">
                    <XIcon size={18} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Stats Row */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Wellbeing Score */}
        <div className="glass-card animate-fade-up" style={{ animationDelay: '100ms' }}>
          <h3 className="text-sm font-medium text-dim mb-4 flex items-center gap-2">
            <ShieldCheck size={16} className="text-primary" /> Wellbeing Score
          </h3>
          {wellbeing && (
            <>
              <WellbeingGauge score={wellbeing.score} color={wellbeing.color} />
              <p className="text-center text-sm font-medium mt-3" style={{ color: wellbeing.color }}>
                {wellbeing.level.charAt(0).toUpperCase() + wellbeing.level.slice(1)}
              </p>
              <div className="mt-4 space-y-2">
                {[
                  { label: 'Buget', val: wellbeing.budget_adherence, max: 40, color: '#3B82F6' },
                  { label: 'Economii', val: wellbeing.savings_progress, max: 30, color: '#10B981' },
                  { label: 'Streak', val: wellbeing.streak_bonus, max: 15, color: '#F59E0B' },
                  { label: 'Mood', val: wellbeing.mood_factor, max: 15, color: '#EC4899' },
                ].map(b => (
                  <div key={b.label} className="flex items-center gap-3 text-xs">
                    <span className="w-16 text-dim">{b.label}</span>
                    <div className="flex-1 h-1.5 bg-surface-hover rounded-full overflow-hidden">
                      <div className="h-full rounded-full transition-all duration-1000" style={{
                        width: `${(b.val / b.max) * 100}%`, background: b.color
                      }} />
                    </div>
                    <span className="w-8 text-right text-dim">{Math.round(b.val)}</span>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>

        {/* Streak */}
        <StatCard
          icon={Flame}
          label="Streak curent"
          value={`${streak?.current_streak || 0} zile`}
          sub={streak?.next_milestone ? `🎯 Următorul milestone: ${streak.next_milestone} zile` : '🏆 Streak maxim atins!'}
          color="#FF6B00"
          delay={200}
        />

        {/* Budget Remaining */}
        <div className="glass-card animate-fade-up" style={{ animationDelay: '300ms' }}>
          <div className="flex items-start justify-between mb-3">
            <div className="w-10 h-10 rounded-xl flex items-center justify-center bg-[#3B82F620]">
              <Wallet size={20} className="text-blue-400" />
            </div>
            <span className={`text-xs font-medium px-2.5 py-1 rounded-full ${
              budgetPct <= 70 ? 'bg-success/10 text-success' :
              budgetPct <= 100 ? 'bg-warning/10 text-warning' : 'bg-danger/10 text-danger'
            }`}>
              {budgetPct}% utilizat
            </span>
          </div>
          <p className="text-2xl font-bold text-white">{summary?.remaining?.toLocaleString('ro-RO')} RON</p>
          <p className="text-sm text-dim mt-1">Buget rămas luna aceasta</p>
          <div className="mt-4 h-2 bg-surface-hover rounded-full overflow-hidden">
            <div className="h-full rounded-full transition-all duration-1000" style={{
              width: `${Math.min(budgetPct, 100)}%`,
              background: budgetPct <= 70 ? '#10B981' : budgetPct <= 100 ? '#F59E0B' : '#EF4444'
            }} />
          </div>
          <div className="flex justify-between text-xs text-dim mt-2">
            <span>{summary?.total_spent?.toLocaleString('ro-RO')} cheltuit</span>
            <span>{summary?.monthly_budget?.toLocaleString('ro-RO')} buget</span>
          </div>
          {summary?.total_bundled_savings > 0 && (
            <p className="text-xs text-success mt-3 flex items-center gap-1">
              <Zap size={12} /> {summary.total_bundled_savings} RON economisiți prin Temptation Bundling
            </p>
          )}
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Category Pie */}
        <div className="glass-card animate-fade-up" style={{ animationDelay: '400ms' }}>
          <h3 className="text-sm font-medium text-dim mb-4">Cheltuieli pe categorii</h3>
          {pieData.length > 0 ? (
            <div className="flex items-center gap-4">
              <div className="w-48 h-48">
                <ResponsiveContainer>
                  <PieChart>
                    <Pie data={pieData} cx="50%" cy="50%" innerRadius={50} outerRadius={75}
                      dataKey="value" paddingAngle={2} stroke="none">
                      {pieData.map((d, i) => <Cell key={i} fill={d.color} />)}
                    </Pie>
                    <Tooltip
                      contentStyle={{ background: '#1C2030', border: '1px solid #1E2231', borderRadius: 12, color: '#F1F3F5' }}
                      formatter={(val) => [`${val} RON`, '']}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="flex-1 space-y-2">
                {pieData.sort((a, b) => b.value - a.value).map(d => (
                  <div key={d.name} className="flex items-center gap-2 text-xs">
                    <div className="w-2.5 h-2.5 rounded-full" style={{ background: d.color }} />
                    <span className="text-dim flex-1">{d.name}</span>
                    <span className="font-medium text-white">{d.value} RON</span>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <p className="text-dim text-sm">Nu sunt date disponibile.</p>
          )}
        </div>

        {/* Score History */}
        <div className="glass-card animate-fade-up" style={{ animationDelay: '500ms' }}>
          <h3 className="text-sm font-medium text-dim mb-4">Evoluția Wellbeing Score</h3>
          {history.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <AreaChart data={history}>
                <defs>
                  <linearGradient id="scoreGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#FF6B00" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#FF6B00" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E2231" />
                <XAxis dataKey="date" tick={{ fill: '#6C7080', fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis domain={[0, 100]} tick={{ fill: '#6C7080', fontSize: 11 }} axisLine={false} tickLine={false} />
                <Tooltip
                  contentStyle={{ background: '#1C2030', border: '1px solid #1E2231', borderRadius: 12, color: '#F1F3F5' }}
                />
                <Area type="monotone" dataKey="score" stroke="#FF6B00" strokeWidth={2}
                  fill="url(#scoreGrad)" dot={{ fill: '#FF6B00', strokeWidth: 0, r: 3 }} />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-dim text-sm">Nu sunt date disponibile.</p>
          )}
        </div>
      </div>

      {/* Triggers */}
      {triggers.length > 0 && (
        <div className="glass-card animate-fade-up" style={{ animationDelay: '600ms' }}>
          <h3 className="text-sm font-medium text-dim mb-4 flex items-center gap-2">
            <AlertTriangle size={16} className="text-warning" /> Spending Insights
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {triggers.map((t, i) => (
              <div key={i} className="bg-surface-hover/50 rounded-xl px-4 py-3 border border-edge">
                <p className="text-sm text-white">{t.message}</p>
                <p className="text-xs text-dim mt-1">
                  {t.type === 'weekday_trigger' ? '📅 Pattern zilnic' :
                   t.type === 'unplanned_high' ? '⚡ Cheltuieli impulsive' :
                   t.type === 'mood_spending' ? '😔 Corelație emoțională' : '💡 Insight'}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Recent Transactions */}
      <div className="glass-card animate-fade-up" style={{ animationDelay: '700ms' }}>
        <h3 className="text-sm font-medium text-dim mb-4">Tranzacții recente</h3>
        <div className="space-y-2">
          {transactions.map(tx => (
            <div key={tx.id} className="flex items-center justify-between py-3 px-3 rounded-xl hover:bg-surface-hover/50 transition-colors">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg flex items-center justify-center text-xs"
                  style={{ background: `${CAT_COLORS[tx.category] || '#6C7080'}20`, color: CAT_COLORS[tx.category] || '#6C7080' }}>
                  {(CAT_LABELS[tx.category] || '?')[0]}
                </div>
                <div>
                  <p className="text-sm font-medium text-white">{tx.description}</p>
                  <p className="text-xs text-dim">
                    {new Date(tx.date).toLocaleDateString('ro-RO', { day: 'numeric', month: 'short' })}
                    {!tx.is_planned && <span className="ml-2 text-warning">● impulsivă</span>}
                  </p>
                </div>
              </div>
              <div className="text-right">
                <p className="text-sm font-semibold text-white">-{tx.amount} RON</p>
                {tx.bundled_savings > 0 && (
                  <p className="text-xs text-success">+{tx.bundled_savings} economii</p>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
