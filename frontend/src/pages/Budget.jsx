import { useState, useEffect } from 'react'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'
import { PiggyBank, AlertCircle, Settings, TrendingUp, TrendingDown, Check, X as XIcon, RefreshCw, Plus, Pause, Play, Trash2, UtensilsCrossed, Home, Car, Clapperboard, HeartPulse, ShoppingBag, Zap, Landmark, Package } from 'lucide-react'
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
const CAT_ICON_COMPONENTS = {
  food: UtensilsCrossed, rent: Home, transport: Car, entertainment: Clapperboard,
  health: HeartPulse, shopping: ShoppingBag, utilities: Zap, savings: Landmark, other: Package,
}

const ALL_CATS = Object.keys(CAT_LABELS)

export default function Budget() {
  const { user, updateUser, refreshCounter } = useAuth()
  const [summary, setSummary] = useState(null)
  const [budgets, setBudgets] = useState([])
  const [history, setHistory] = useState({})
  const [recurring, setRecurring] = useState([])
  const [loading, setLoading] = useState(true)
  const [showSettings, setShowSettings] = useState(false)
  const [showAddRecurring, setShowAddRecurring] = useState(false)
  const [newRecurring, setNewRecurring] = useState({ description: '', amount: '', category: 'utilities', day_of_month: '1' })

  // settings form state
  const [formBudget, setFormBudget] = useState('')
  const [formSavings, setFormSavings] = useState('')
  const [formLimits, setFormLimits] = useState({})
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)

  useEffect(() => { loadData() }, [refreshCounter])

  const loadData = async () => {
    try {
      const [sm, bg, hi, rec] = await Promise.all([
        api.get('/transactions/summary'),
        api.get('/budget/'),
        api.get('/budget/history'),
        api.get('/recurring/'),
      ])
      setSummary(sm.data)
      setBudgets(bg.data)
      setHistory(hi.data || {})
      setRecurring(rec.data || [])
    } catch (err) { console.error(err) }
    finally { setLoading(false) }
  }

  const openSettings = () => {
    const limitsMap = {}
    budgets.forEach(b => { limitsMap[b.category] = String(b.limit) })
    setFormBudget(String(user?.monthly_budget || ''))
    setFormSavings(String(user?.savings_goal || ''))
    setFormLimits(limitsMap)
    setShowSettings(true)
    setSaved(false)
  }

  const saveSettings = async () => {
    setSaving(true)
    try {
      // Save global budget
      await api.put(`/auth/me/budget?monthly_budget=${formBudget}&savings_goal=${formSavings}`)

      // Save each category limit
      await Promise.all(
        ALL_CATS.map(cat => {
          const val = parseFloat(formLimits[cat])
          if (!isNaN(val) && val > 0) {
            return api.post('/budget/', { category: cat, limit: val })
          }
          return Promise.resolve()
        })
      )

      // Reload everything
      await loadData()
      // update user in context
      updateUser({ ...user, monthly_budget: parseFloat(formBudget), savings_goal: parseFloat(formSavings) })
      setSaved(true)
      setTimeout(() => setShowSettings(false), 800)
    } catch (err) {
      console.error(err)
    } finally {
      setSaving(false)
    }
  }

  const toggleRecurring = async (id) => {
    await api.patch(`/recurring/${id}/toggle`)
    setRecurring(prev => prev.map(r => r.id === id ? { ...r, is_active: !r.is_active } : r))
  }

  const deleteRecurring = async (id) => {
    await api.delete(`/recurring/${id}`)
    setRecurring(prev => prev.filter(r => r.id !== id))
  }

  const addRecurring = async () => {
    if (!newRecurring.description || !newRecurring.amount) return
    const res = await api.post('/recurring/', {
      description: newRecurring.description,
      amount: parseFloat(newRecurring.amount),
      category: newRecurring.category,
      day_of_month: parseInt(newRecurring.day_of_month) || 1,
    })
    setRecurring(prev => [...prev, res.data])
    setNewRecurring({ description: '', amount: '', category: 'utilities', day_of_month: '1' })
    setShowAddRecurring(false)
  }

  if (loading) {
    return <div className="flex items-center justify-center h-96">
      <div className="w-10 h-10 border-3 border-primary border-t-transparent rounded-full animate-spin" />
    </div>
  }

  const limitsMap = {}
  budgets.forEach(b => { limitsMap[b.category] = b.limit })

  const categories = ALL_CATS.map(cat => {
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

  const h = (field) => history[field] || { increases: 0, decreases: 0 }

  return (
    <div className="space-y-10">
      <div className="animate-fade-up flex flex-col items-center gap-3">
        <div className="text-center">
          <h1 className="text-2xl font-bold" style={{ color: 'var(--foreground)' }}>Buget</h1>
          <p className="text-dim mt-1">
            {new Date().toLocaleDateString('ro-RO', { month: 'long', year: 'numeric' })}
          </p>
        </div>
        <button
          onClick={openSettings}
          className="flex items-center gap-3 px-10 py-4 bg-primary hover:bg-primary-hover text-white font-semibold rounded-2xl transition-all shadow-md hover:shadow-lg text-base"
        >
          <Settings size={20} />
          Setează bugetul
        </button>
      </div>

      <div className="h-12" />

      {/* Overview Card */}
      <div className="glass-card animate-fade-up" style={{ animationDelay: '100ms' }}>
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl flex items-center justify-center" style={{ background: 'var(--accent)' }}>
              <PiggyBank size={24} className="text-primary" />
            </div>
            <div>
              <p className="text-xl font-bold" style={{ color: 'var(--foreground)' }}>
                {totalSpent.toLocaleString('ro-RO')} / {totalBudget.toLocaleString('ro-RO')} RON
              </p>
              <p className="text-sm text-dim">Total cheltuieli luna aceasta</p>
            </div>
          </div>
          <div className={`text-sm font-semibold px-3 py-1.5 rounded-full ${
            totalPct <= 70 ? 'bg-emerald-100 text-emerald-700' :
            totalPct <= 100 ? 'bg-amber-100 text-amber-700' : 'bg-red-100 text-red-700'
          }`}>
            {totalPct}%
          </div>
        </div>
        <div className="h-3 rounded-full overflow-hidden" style={{ background: 'var(--muted)' }}>
          <div className="h-full rounded-full transition-all duration-1000" style={{
            width: `${Math.min(totalPct, 100)}%`,
            background: totalPct <= 70 ? '#10B981' : totalPct <= 100 ? '#F59E0B' : '#EF4444'
          }} />
        </div>

        {/* Global budget change history */}
        <div className="flex items-center gap-6 mt-4 pt-4" style={{ borderTop: '1px solid var(--border)' }}>
          <div className="flex items-center gap-2 text-xs" style={{ color: 'var(--muted-foreground)' }}>
            <span className="font-semibold" style={{ color: 'var(--foreground)' }}>Buget lunar</span>
            <span className="flex items-center gap-1 text-emerald-600"><TrendingUp size={12} /> {h('monthly_budget').increases} creșteri</span>
            <span className="flex items-center gap-1 text-red-500"><TrendingDown size={12} /> {h('monthly_budget').decreases} scăderi</span>
          </div>
          <div className="flex items-center gap-2 text-xs" style={{ color: 'var(--muted-foreground)' }}>
            <span className="font-semibold" style={{ color: 'var(--foreground)' }}>Obiectiv economii</span>
            <span className="flex items-center gap-1 text-emerald-600"><TrendingUp size={12} /> {h('savings_goal').increases} creșteri</span>
            <span className="flex items-center gap-1 text-red-500"><TrendingDown size={12} /> {h('savings_goal').decreases} scăderi</span>
          </div>
        </div>
      </div>

      <div className="h-12" />

      {/* Chart */}
      {chartData.length > 0 && (
        <div className="glass-card animate-fade-up" style={{ animationDelay: '200ms' }}>
          <h3 className="text-sm font-semibold mb-4" style={{ color: 'var(--foreground)' }}>Cheltuieli vs. Limită pe categorie</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={chartData} layout="vertical" margin={{ left: 20 }}>
              <XAxis type="number" tick={{ fill: '#94A3B8', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis type="category" dataKey="name" tick={{ fill: '#64748B', fontSize: 12 }} axisLine={false} tickLine={false} width={100} />
              <Tooltip
                contentStyle={{ background: 'var(--card)', border: '1px solid var(--border)', borderRadius: 12, color: 'var(--foreground)', boxShadow: '0 4px 12px rgba(0,0,0,0.1)' }}
                formatter={(val) => [`${val} RON`, '']}
              />
              <Bar dataKey="spent" radius={[0, 6, 6, 0]} barSize={20}>
                {chartData.map((d, i) => <Cell key={i} fill={d.color} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      <div className="h-12" />

      {/* Category Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {categories.map((c, i) => (
          <div key={c.cat} className="glass-card animate-fade-up" style={{ animationDelay: `${300 + i * 50}ms` }}>
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-3">
                <span className="w-8 h-8 flex items-center justify-center rounded-lg" style={{ background: 'var(--accent)', color: CAT_COLORS[c.cat] }}>{(() => { const Icon = CAT_ICON_COMPONENTS[c.cat]; return <Icon size={18} /> })()}</span>
                <div>
                  <p className="font-semibold" style={{ color: 'var(--foreground)' }}>{CAT_LABELS[c.cat]}</p>
                  <p className="text-xs text-dim">{c.spent.toFixed(0)} / {c.limit > 0 ? `${c.limit} RON` : '—'}</p>
                </div>
              </div>
              {c.limit > 0 && (
                <span className={`text-sm font-semibold px-2.5 py-1 rounded-full ${
                  c.pct <= 70 ? 'bg-emerald-100 text-emerald-700' :
                  c.pct <= 100 ? 'bg-amber-100 text-amber-700' : 'bg-red-100 text-red-700'
                }`}>
                  {c.pct}%
                </span>
              )}
            </div>
            {c.limit > 0 && (
              <div className="h-2 rounded-full overflow-hidden" style={{ background: 'var(--muted)' }}>
                <div className="h-full rounded-full transition-all duration-700" style={{
                  width: `${Math.min(c.pct, 100)}%`, background: CAT_COLORS[c.cat]
                }} />
              </div>
            )}
            {c.pct > 100 && (
              <p className="text-xs text-danger mt-2 flex items-center gap-1">
                <AlertCircle size={12} /> Depășit cu {(c.spent - c.limit).toFixed(0)} RON
              </p>
            )}
            {/* Per-category change history */}
            {(h(c.cat).increases > 0 || h(c.cat).decreases > 0) && (
              <div className="flex items-center gap-3 mt-2 pt-2 text-xs" style={{ borderTop: '1px solid var(--border)', color: 'var(--muted-foreground)' }}>
                <span className="flex items-center gap-1 text-emerald-600"><TrendingUp size={10} /> {h(c.cat).increases}×</span>
                <span className="flex items-center gap-1 text-red-400"><TrendingDown size={10} /> {h(c.cat).decreases}×</span>
                <span>modificări limită</span>
              </div>
            )}
          </div>
        ))}
      </div>

      <div className="h-12" />

      {/* Recurring Payments Section */}
      <div className="glass-card animate-fade-up" style={{ animationDelay: '500ms' }}>
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: 'var(--accent)' }}>
              <RefreshCw size={18} className="text-primary" />
            </div>
            <div>
              <p className="font-semibold" style={{ color: 'var(--foreground)' }}>Plăți recurente</p>
              <p className="text-xs text-dim">{recurring.filter(r => r.is_active).length} active · {recurring.reduce((s, r) => r.is_active ? s + r.amount : s, 0).toLocaleString('ro-RO')} RON/lună</p>
            </div>
          </div>
          <button
            onClick={() => setShowAddRecurring(true)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-sm font-medium transition-all"
            style={{ background: 'var(--accent)', color: 'var(--primary)' }}
          >
            <Plus size={15} /> Adaugă
          </button>
        </div>

        {recurring.length === 0 ? (
          <p className="text-sm text-dim text-center py-4">Nicio plată recurentă setată.</p>
        ) : (
          <div className="space-y-2">
            {recurring.map(r => (
              <div key={r.id} className="flex items-center gap-3 p-3 rounded-xl transition-all"
                style={{ background: 'var(--muted)', opacity: r.is_active ? 1 : 0.5 }}>
                <span className="w-7 h-7 flex items-center justify-center rounded-lg shrink-0" style={{ background: 'var(--accent)', color: CAT_COLORS[r.category] || '#6C7080' }}>{(() => { const Icon = CAT_ICON_COMPONENTS[r.category] || Package; return <Icon size={16} /> })()}</span>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium truncate" style={{ color: 'var(--foreground)' }}>{r.description}</p>
                  <p className="text-xs text-dim">
                    {r.amount.toLocaleString('ro-RO')} RON · ziua {r.day_of_month} a lunii
                    {!r.is_active && <span className="ml-2 text-amber-500 font-medium">· Pausat</span>}
                  </p>
                </div>
                <div className="flex items-center gap-1 shrink-0">
                  <button
                    onClick={() => toggleRecurring(r.id)}
                    title={r.is_active ? 'Pausează' : 'Reactivează'}
                    className="p-1.5 rounded-lg transition-all hover:opacity-70"
                    style={{ color: r.is_active ? 'var(--muted-foreground)' : 'var(--primary)' }}
                  >
                    {r.is_active ? <Pause size={15} /> : <Play size={15} />}
                  </button>
                  <button
                    onClick={() => deleteRecurring(r.id)}
                    title="Șterge"
                    className="p-1.5 rounded-lg transition-all hover:opacity-70"
                    style={{ color: '#ef4444' }}
                  >
                    <Trash2 size={15} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Add Recurring Modal */}
      {showAddRecurring && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4"
          style={{ background: 'rgba(0,0,0,0.5)', backdropFilter: 'blur(4px)' }}
          onClick={e => { if (e.target === e.currentTarget) setShowAddRecurring(false) }}>
          <div className="w-full max-w-2xl rounded-3xl shadow-2xl overflow-hidden"
            style={{ background: 'var(--card)', border: '1px solid var(--border)' }}>
            <div className="flex items-center justify-between" style={{ padding: '2rem 3rem', borderBottom: '1px solid var(--border)' }}>
              <p className="font-bold" style={{ color: 'var(--foreground)' }}>Adaugă plată recurentă</p>
              <button onClick={() => setShowAddRecurring(false)} className="p-1.5 rounded-lg" style={{ color: 'var(--muted-foreground)' }}>
                <XIcon size={18} />
              </button>
            </div>
            <div className="space-y-4" style={{ padding: '2rem 3rem' }}>
              <div>
                <label className="text-sm font-medium block mb-1" style={{ color: 'var(--foreground)' }}>Descriere</label>
                <input
                  type="text"
                  placeholder="ex: Netflix, Chirie, Abonament gym..."
                  value={newRecurring.description}
                  onChange={e => setNewRecurring(p => ({ ...p, description: e.target.value }))}
                  className="w-full px-3 py-2 rounded-xl text-sm focus:outline-none"
                  style={{ background: 'var(--muted)', border: '1px solid var(--border)', color: 'var(--foreground)' }}
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-sm font-medium block mb-1" style={{ color: 'var(--foreground)' }}>Sumă (RON)</label>
                  <input
                    type="number" min="0"
                    value={newRecurring.amount}
                    onChange={e => setNewRecurring(p => ({ ...p, amount: e.target.value }))}
                    className="w-full px-3 py-2 rounded-xl text-sm focus:outline-none"
                    style={{ background: 'var(--muted)', border: '1px solid var(--border)', color: 'var(--foreground)' }}
                  />
                </div>
                <div>
                  <label className="text-sm font-medium block mb-1" style={{ color: 'var(--foreground)' }}>Ziua lunii</label>
                  <input
                    type="number" min="1" max="28"
                    value={newRecurring.day_of_month}
                    onChange={e => setNewRecurring(p => ({ ...p, day_of_month: e.target.value }))}
                    className="w-full px-3 py-2 rounded-xl text-sm focus:outline-none"
                    style={{ background: 'var(--muted)', border: '1px solid var(--border)', color: 'var(--foreground)' }}
                  />
                </div>
              </div>
              <div>
                <label className="text-sm font-medium block mb-1" style={{ color: 'var(--foreground)' }}>Categorie</label>
                <select
                  value={newRecurring.category}
                  onChange={e => setNewRecurring(p => ({ ...p, category: e.target.value }))}
                  className="w-full px-3 py-2 rounded-xl text-sm focus:outline-none"
                  style={{ background: 'var(--muted)', border: '1px solid var(--border)', color: 'var(--foreground)' }}
                >
                  {ALL_CATS.map(cat => (
                    <option key={cat} value={cat}>{CAT_LABELS[cat]}</option>
                  ))}
                </select>
              </div>
            </div>
            <div className="flex items-center justify-end gap-3" style={{ padding: '1.5rem 3rem', borderTop: '1px solid var(--border)' }}>
              <button onClick={() => setShowAddRecurring(false)}
                className="px-4 py-2 rounded-xl text-sm font-medium"
                style={{ color: 'var(--muted-foreground)' }}>Anulează</button>
              <button onClick={addRecurring}
                className="px-5 py-2 rounded-xl text-sm font-semibold"
                style={{ background: 'var(--primary)', color: 'white' }}>Adaugă</button>
            </div>
          </div>
        </div>
      )}

      {/* Settings Modal */}
      {showSettings && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4"
          style={{ background: 'rgba(0,0,0,0.5)', backdropFilter: 'blur(4px)' }}
          onClick={e => { if (e.target === e.currentTarget) setShowSettings(false) }}>
          <div className="w-full max-w-2xl rounded-3xl shadow-2xl overflow-hidden max-h-[90vh] flex flex-col"
            style={{ background: 'var(--card)', border: '1px solid var(--border)' }}>

            {/* Modal header */}
            <div className="flex items-center justify-between" style={{ padding: '2rem 3rem', borderBottom: '1px solid var(--border)' }}>
              <div className="flex items-center gap-2">
                <Settings size={18} className="text-primary" />
                <h2 className="text-lg font-bold" style={{ color: 'var(--foreground)' }}>Setează bugetul</h2>
              </div>
              <button onClick={() => setShowSettings(false)}
                className="p-1.5 rounded-lg transition-all"
                style={{ color: 'var(--muted-foreground)' }}
                onMouseEnter={e => e.currentTarget.style.background = 'var(--accent)'}
                onMouseLeave={e => e.currentTarget.style.background = 'transparent'}>
                <XIcon size={18} />
              </button>
            </div>

            {/* Modal body */}
            <div className="overflow-y-auto flex-1 space-y-6" style={{ padding: '2rem 3rem' }}>

              {/* Global settings */}
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider mb-3" style={{ color: 'var(--muted-foreground)' }}>General</p>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-sm font-medium block mb-1" style={{ color: 'var(--foreground)' }}>
                      Buget lunar (RON)
                    </label>
                    <div className="flex items-center gap-2 text-xs mb-1" style={{ color: 'var(--muted-foreground)' }}>
                      <span className="text-emerald-600 flex items-center gap-0.5"><TrendingUp size={10} /> {h('monthly_budget').increases}</span>
                      <span className="text-red-400 flex items-center gap-0.5"><TrendingDown size={10} /> {h('monthly_budget').decreases}</span>
                      <span>modificări</span>
                    </div>
                    <input type="number" min="0" value={formBudget}
                      onChange={e => setFormBudget(e.target.value)}
                      className="w-full px-3 py-2 rounded-xl text-sm focus:outline-none transition-all"
                      style={{ background: 'var(--muted)', border: '1px solid var(--border)', color: 'var(--foreground)' }}
                      onFocus={e => e.target.style.borderColor = 'var(--primary)'}
                      onBlur={e => e.target.style.borderColor = 'var(--border)'}
                    />
                  </div>
                  <div>
                    <label className="text-sm font-medium block mb-1" style={{ color: 'var(--foreground)' }}>
                      Obiectiv economii (RON)
                    </label>
                    <div className="flex items-center gap-2 text-xs mb-1" style={{ color: 'var(--muted-foreground)' }}>
                      <span className="text-emerald-600 flex items-center gap-0.5"><TrendingUp size={10} /> {h('savings_goal').increases}</span>
                      <span className="text-red-400 flex items-center gap-0.5"><TrendingDown size={10} /> {h('savings_goal').decreases}</span>
                      <span>modificări</span>
                    </div>
                    <input type="number" min="0" value={formSavings}
                      onChange={e => setFormSavings(e.target.value)}
                      className="w-full px-3 py-2 rounded-xl text-sm focus:outline-none transition-all"
                      style={{ background: 'var(--muted)', border: '1px solid var(--border)', color: 'var(--foreground)' }}
                      onFocus={e => e.target.style.borderColor = 'var(--primary)'}
                      onBlur={e => e.target.style.borderColor = 'var(--border)'}
                    />
                  </div>
                </div>
              </div>

              {/* Per-category limits */}
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider mb-3" style={{ color: 'var(--muted-foreground)' }}>Limite pe categorie</p>
                <div className="space-y-3">
                  {ALL_CATS.map(cat => (
                    <div key={cat} className="flex items-center gap-3">
                      <span className="w-7 h-7 flex items-center justify-center rounded-lg shrink-0" style={{ background: 'var(--accent)', color: CAT_COLORS[cat] }}>{(() => { const Icon = CAT_ICON_COMPONENTS[cat]; return <Icon size={16} /> })()}</span>
                      <div className="flex-1">
                        <div className="flex items-center justify-between mb-0.5">
                          <span className="text-sm font-medium" style={{ color: 'var(--foreground)' }}>{CAT_LABELS[cat]}</span>
                          <div className="flex items-center gap-2 text-xs" style={{ color: 'var(--muted-foreground)' }}>
                            <span className="text-emerald-600 flex items-center gap-0.5"><TrendingUp size={10} /> {h(cat).increases}</span>
                            <span className="text-red-400 flex items-center gap-0.5"><TrendingDown size={10} /> {h(cat).decreases}</span>
                          </div>
                        </div>
                        <input type="number" min="0" placeholder="0 = fără limită"
                          value={formLimits[cat] || ''}
                          onChange={e => setFormLimits(prev => ({ ...prev, [cat]: e.target.value }))}
                          className="w-full px-3 py-1.5 rounded-lg text-sm focus:outline-none transition-all"
                          style={{ background: 'var(--muted)', border: '1px solid var(--border)', color: 'var(--foreground)' }}
                          onFocus={e => e.target.style.borderColor = `${CAT_COLORS[cat]}`}
                          onBlur={e => e.target.style.borderColor = 'var(--border)'}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Modal footer */}
            <div className="flex items-center justify-end gap-3" style={{ padding: '1.5rem 3rem', borderTop: '1px solid var(--border)' }}>
              <button onClick={() => setShowSettings(false)}
                className="px-4 py-2 rounded-xl text-sm font-medium transition-all"
                style={{ color: 'var(--muted-foreground)' }}>
                Anulează
              </button>
              <button onClick={saveSettings} disabled={saving || saved}
                className="px-5 py-2 rounded-xl text-sm font-semibold transition-all flex items-center gap-2"
                style={{ background: saved ? '#10B981' : 'var(--primary)', color: 'white', opacity: saving ? 0.7 : 1 }}>
                {saved ? <><Check size={15} /> Salvat!</> : saving ? 'Se salvează...' : 'Salvează'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
