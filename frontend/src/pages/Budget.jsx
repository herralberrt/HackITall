import { useState, useEffect } from 'react'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'
import { PiggyBank, TrendingUp, AlertCircle } from 'lucide-react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'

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
const CAT_ICONS = {
  food: '🍕', rent: '🏠', transport: '🚗', entertainment: '🎬',
  health: '💊', shopping: '🛍️', utilities: '💡', savings: '💰', other: '📦',
}

export default function Budget() {
  const { user } = useAuth()
  const [summary, setSummary] = useState(null)
  const [budgets, setBudgets] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    try {
      const [sm, bg] = await Promise.all([
        api.get('/transactions/summary'),
        api.get('/budget/'),
      ])
      setSummary(sm.data)
      setBudgets(bg.data)
    } catch (err) { console.error(err) }
    finally { setLoading(false) }
  }

  if (loading) {
    return <div className="flex items-center justify-center h-96">
      <div className="w-10 h-10 border-3 border-primary border-t-transparent rounded-full animate-spin" />
    </div>
  }

  const limitsMap = {}
  budgets.forEach(b => { limitsMap[b.category] = b.limit })

  const categories = Object.keys(CAT_LABELS).map(cat => {
    const spent = summary?.by_category?.[cat] || 0
    const limit = limitsMap[cat] || 0
    const pct = limit > 0 ? Math.round((spent / limit) * 100) : 0
    return { cat, spent, limit, pct }
  }).filter(c => c.limit > 0 || c.spent > 0).sort((a, b) => b.spent - a.spent)

  const chartData = categories.filter(c => c.spent > 0).map(c => ({
    name: CAT_LABELS[c.cat],
    spent: Math.round(c.spent),
    limit: c.limit,
    color: CAT_COLORS[c.cat],
  }))

  const totalSpent = summary?.total_spent || 0
  const totalBudget = summary?.monthly_budget || user?.monthly_budget || 4500
  const totalPct = Math.round((totalSpent / totalBudget) * 100)

  return (
    <div className="space-y-6">
      <div className="animate-fade-up">
        <h1 className="text-2xl font-bold text-slate-800">Buget</h1>
        <p className="text-dim mt-1">
          {new Date().toLocaleDateString('ro-RO', { month: 'long', year: 'numeric' })}
        </p>
      </div>

      {/* Overview Card */}
      <div className="glass-card animate-fade-up" style={{ animationDelay: '100ms' }}>
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center">
              <PiggyBank size={24} className="text-primary" />
            </div>
            <div>
              <p className="text-xl font-bold text-slate-800">{totalSpent.toLocaleString('ro-RO')} / {totalBudget.toLocaleString('ro-RO')} RON</p>
              <p className="text-sm text-dim">Total cheltuieli luna aceasta</p>
            </div>
          </div>
          <div className={`text-sm font-semibold px-3 py-1.5 rounded-full ${
            totalPct <= 70 ? 'bg-success/10 text-success' :
            totalPct <= 100 ? 'bg-warning/10 text-warning' : 'bg-danger/10 text-danger'
          }`}>
            {totalPct}%
          </div>
        </div>
        <div className="h-3 bg-slate-100 rounded-full overflow-hidden">
          <div className="h-full rounded-full transition-all duration-1000" style={{
            width: `${Math.min(totalPct, 100)}%`,
            background: totalPct <= 70 ? '#10B981' : totalPct <= 100 ? '#F59E0B' : '#EF4444'
          }} />
        </div>
      </div>

      {/* Chart */}
      <div className="glass-card animate-fade-up" style={{ animationDelay: '200ms' }}>
        <h3 className="text-sm font-semibold text-slate-700 mb-4">Cheltuieli vs. Limită pe categorie</h3>
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={chartData} layout="vertical" margin={{ left: 20 }}>
            <XAxis type="number" tick={{ fill: '#94A3B8', fontSize: 11 }} axisLine={false} tickLine={false} />
            <YAxis type="category" dataKey="name" tick={{ fill: '#64748B', fontSize: 12 }} axisLine={false} tickLine={false} width={100} />
            <Tooltip
              contentStyle={{ background: '#FFFFFF', border: '1px solid #E2E8F0', borderRadius: 12, color: '#0F172A', boxShadow: '0 4px 12px rgba(0,0,0,0.1)' }}
              formatter={(val) => [`${val} RON`, '']}
            />
            <Bar dataKey="spent" radius={[0, 6, 6, 0]} barSize={20}>
              {chartData.map((d, i) => <Cell key={i} fill={d.color} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Category Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {categories.map((c, i) => (
          <div key={c.cat} className="glass-card animate-fade-up" style={{ animationDelay: `${300 + i * 50}ms` }}>
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-3">
                <span className="text-2xl">{CAT_ICONS[c.cat]}</span>
                <div>
                  <p className="font-semibold text-slate-800">{CAT_LABELS[c.cat]}</p>
                  <p className="text-xs text-dim">{c.spent.toFixed(0)} / {c.limit > 0 ? `${c.limit} RON` : '—'}</p>
                </div>
              </div>
              {c.limit > 0 && (
                <span className={`text-sm font-semibold px-2.5 py-1 rounded-full ${
                  c.pct <= 70 ? 'bg-success/10 text-success' :
                  c.pct <= 100 ? 'bg-warning/10 text-warning' : 'bg-danger/10 text-danger'
                }`}>
                  {c.pct}%
                </span>
              )}
            </div>
            {c.limit > 0 && (
              <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                <div className="h-full rounded-full transition-all duration-700" style={{
                  width: `${Math.min(c.pct, 100)}%`,
                  background: CAT_COLORS[c.cat]
                }} />
              </div>
            )}
            {c.pct > 100 && (
              <p className="text-xs text-danger mt-2 flex items-center gap-1">
                <AlertCircle size={12} /> Depășit cu {(c.spent - c.limit).toFixed(0)} RON
              </p>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
