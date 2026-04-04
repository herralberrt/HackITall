import { useState, useEffect } from 'react'
import { useAuth } from '../context/AuthContext'
import api from '../services/api'
import {
  Flame, TrendingDown, TrendingUp, Wallet, AlertTriangle,
  Clock, Check, X as XIcon, Zap, ShieldCheck, Brain, Newspaper, TrendingDown as TrendDown,
  LineChart as LineChartIcon, UserCircle2, Plus, Trash2
} from 'lucide-react'
import {
  PieChart, Pie, Cell, ResponsiveContainer, Tooltip,
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  ScatterChart, Scatter, ZAxis, Legend,
  BarChart, Bar, ComposedChart, Line, ReferenceLine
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

const TOOLTIP_STYLE = {
  background: 'var(--card)',
  border: '1px solid var(--border)',
  borderRadius: 12,
  color: 'var(--foreground)',
  boxShadow: '0 4px 12px rgba(0,0,0,0.1)',
  fontSize: 12,
}

function WellbeingGauge({ score, color }) {
  const R = 72, C = 2 * Math.PI * R
  const offset = C * (1 - Math.min(score, 100) / 100)

  return (
    <div className="relative w-44 h-44 mx-auto">
      <svg viewBox="0 0 160 160" className="w-full h-full -rotate-90">
        <circle cx="80" cy="80" r={R} fill="none" stroke="#E2E8F0" strokeWidth="10" />
        <circle
          cx="80" cy="80" r={R} fill="none" stroke={color} strokeWidth="10"
          strokeDasharray={C} strokeDashoffset={offset} strokeLinecap="round"
          className="gauge-ring" style={{ '--circumference': C, '--offset': offset }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-4xl font-bold" style={{ color: 'var(--foreground)' }}>{Math.round(score)}</span>
        <span className="text-xs mt-1" style={{ color: 'var(--muted-foreground)' }}>/ 100</span>
      </div>
    </div>
  )
}

function StatCard({ icon: Icon, label, value, sub, color, delay = 0, cardClass = '' }) {
  return (
    <div className={`glass-card animate-fade-up ${cardClass}`} style={{ animationDelay: `${delay}ms` }}>
      <div className="flex items-start justify-between mb-3">
        <div className="w-11 h-11 rounded-2xl flex items-center justify-center shadow-sm" style={{ background: color, boxShadow: `0 4px 14px ${color}50` }}>
          <Icon size={20} className="text-white" />
        </div>
      </div>
      <p className="text-2xl font-bold" style={{ color: 'var(--foreground)' }}>{value}</p>
      <p className="text-sm mt-1" style={{ color: 'var(--muted-foreground)' }}>{label}</p>
      {sub && <p className="text-xs mt-2 font-semibold" style={{ color }}>{sub}</p>}
    </div>
  )
}

export default function Home() {
  const { user, refreshCounter } = useAuth()
  const [wellbeing, setWellbeing] = useState(null)
  const [streak, setStreak] = useState(null)
  const [summary, setSummary] = useState(null)
  const [history, setHistory] = useState([])
  const [triggers, setTriggers] = useState([])
  const [pending, setPending] = useState([])
  const [transactions, setTransactions] = useState([])
  const [allTx, setAllTx] = useState([])
  const [worldInsights, setWorldInsights] = useState(null)
  const [customEvents, setCustomEvents] = useState([])
  const [showAddNews, setShowAddNews] = useState(false)
  const [addNewsForm, setAddNewsForm] = useState({ title: '', source: '', url: '', impact: 'neutral', category: 'global', financial_tip: '' })
  const [addingNews, setAddingNews] = useState(false)
  const [personality, setPersonality] = useState(null)
  const [forecast, setForecast] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadData()
  }, [refreshCounter])

  const loadData = async () => {
    try {
      const [wb, st, sm, hi, tr, pd, tx, all, wi] = await Promise.all([
        api.get('/wellbeing/score'),
        api.get('/habits/'),
        api.get('/transactions/summary'),
        api.get('/wellbeing/history'),
        api.get('/wellbeing/triggers'),
        api.get('/transactions/pending'),
        api.get('/transactions/?limit=5'),
        api.get('/transactions/?limit=60'),
        api.get('/world-events/insights'),
      ])
      setWellbeing(wb.data)
      setStreak(st.data)
      setSummary(sm.data)
      setHistory(hi.data)
      setTriggers(tr.data)
      setPending(pd.data)
      setTransactions(tx.data)
      setAllTx(all.data)
      setWorldInsights(wi.data)
      setCustomEvents(wi.data.custom_events || [])
    } catch (err) {
      console.error('Failed to load dashboard:', err)
    } finally {
      setLoading(false)
    }
    // ML insights — non-blocking
    try {
      const [mlP, mlF] = await Promise.all([
        api.get('/ml/personality'),
        api.get('/ml/forecast?months_ahead=4'),
      ])
      setPersonality(mlP.data)
      setForecast(mlF.data)
    } catch (err) {
      console.error('ML insights failed:', err)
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

  const addCustomNews = async (e) => {
    e.preventDefault()
    setAddingNews(true)
    try {
      await api.post('/world-events/custom', addNewsForm)
      const { data } = await api.get('/world-events/insights')
      setWorldInsights(data)
      setCustomEvents(data.custom_events || [])
      setShowAddNews(false)
      setAddNewsForm({ title: '', source: '', url: '', impact: 'neutral', category: 'global', financial_tip: '' })
    } catch (err) { console.error(err) }
    finally { setAddingNews(false) }
  }

  const deleteCustomNews = async (idx) => {
    try {
      await api.delete(`/world-events/custom/${idx}`)
      const { data } = await api.get('/world-events/insights')
      setWorldInsights(data)
      setCustomEvents(data.custom_events || [])
    } catch (err) { console.error(err) }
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

  // Scatter data: each transaction as a point (dayOfMonth, amount, category)
  const scatterByCat = {}
  allTx.forEach(tx => {
    const cat = tx.category || 'other'
    if (!scatterByCat[cat]) scatterByCat[cat] = []
    const d = new Date(tx.date)
    scatterByCat[cat].push({ x: d.getDate(), y: Math.round(tx.amount), z: 1, desc: tx.description })
  })
  const topCats = Object.entries(scatterByCat).sort((a, b) => b[1].length - a[1].length).slice(0, 5)

  return (
    <div>
      {/* Header */}
      <div className="animate-fade-up text-center py-6">
        <h1 className="text-3xl font-bold">
          <span className="gradient-heading">Bine ai revenit,&nbsp;</span>
          <span style={{ color: 'var(--foreground)' }}>{user?.full_name?.split(' ')[0] || 'Alex'}!</span>
        </h1>
        <p className="text-dim mt-3 text-base">
          {new Date().toLocaleDateString('ro-RO', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}
        </p>
      </div>

      {/* Pending Transactions (24h Enforcer) */}
      {pending.length > 0 && (
        <div className="glass-card animate-fade-up border-amber-200 bg-amber-50" style={{ animationDelay: '50ms', marginTop: '3rem' }}>
          <div className="flex items-center gap-2 mb-4">
            <Clock size={20} className="text-warning" />
            <h3 className="font-semibold text-amber-800">24h Enforcer — Cheltuieli în așteptare</h3>
          </div>
          <p className="text-sm text-amber-700 mb-4">
            Aceste cheltuieli au fost amânate 24h. Încă le vrei?
          </p>
          <div className="space-y-3">
            {pending.map(tx => (
              <div key={tx.id} className="flex items-center justify-between bg-white rounded-xl px-4 py-3 border border-amber-100">
                <div>
                  <p className="font-medium text-slate-800">{tx.description}</p>
                  <p className="text-sm text-dim">{tx.amount} RON · {CAT_LABELS[tx.category] || tx.category}</p>
                </div>
                <div className="flex gap-2">
                  <button onClick={() => handlePending(tx.id, true)}
                    className="p-2 bg-emerald-50 text-success rounded-lg hover:bg-emerald-100 transition-all border border-emerald-200" title="Confirmă">
                    <Check size={18} />
                  </button>
                  <button onClick={() => handlePending(tx.id, false)}
                    className="p-2 bg-red-50 text-danger rounded-lg hover:bg-red-100 transition-all border border-red-200" title="Renunță">
                    <XIcon size={18} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Stats Row */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6" style={{ marginTop: '3rem' }}>
        {/* Wellbeing Score */}
        <div className="glass-card card-orange animate-fade-up" style={{ animationDelay: '100ms' }}>
          <h3 className="text-sm font-semibold text-slate-700 mb-4 flex items-center gap-2">
            <ShieldCheck size={16} className="text-primary" /> Wellbeing Score
          </h3>
          {wellbeing && (
            <>
              <WellbeingGauge score={wellbeing.score} color={wellbeing.color} />
              <p className="text-center text-sm font-semibold mt-3" style={{ color: wellbeing.color }}>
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
                    <div className="flex-1 h-1.5 bg-slate-100 rounded-full overflow-hidden">
                      <div className="h-full rounded-full transition-all duration-1000" style={{
                        width: `${(b.val / b.max) * 100}%`, background: b.color
                      }} />
                    </div>
                    <span className="w-8 text-right text-slate-600 font-medium">{Math.round(b.val)}</span>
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
          sub={streak?.next_milestone ? `🎯 Următor milestone: ${streak.next_milestone} zile` : '🏆 Streak maxim atins!'}
          color="#FF6B00"
          delay={200}
          cardClass="card-orange"
        />

        {/* Budget Remaining */}
        <div className="glass-card card-blue animate-fade-up" style={{ animationDelay: '300ms' }}>
          <div className="flex items-start justify-between mb-3">
            <div className="w-11 h-11 rounded-2xl flex items-center justify-center shadow-sm" style={{ background: '#3B82F6', boxShadow: '0 4px 14px #3B82F650' }}>
              <Wallet size={20} className="text-white" />
            </div>
            <span className={`text-xs font-semibold px-2.5 py-1 rounded-full ${
              budgetPct <= 70 ? 'bg-emerald-50 text-emerald-700' :
              budgetPct <= 100 ? 'bg-amber-50 text-amber-700' : 'bg-red-50 text-red-700'
            }`}>
              {budgetPct}% utilizat
            </span>
          </div>
          <p className="text-2xl font-bold text-slate-800">{summary?.remaining?.toLocaleString('ro-RO')} RON</p>
          <p className="text-sm text-dim mt-1">Buget rămas luna aceasta</p>
          <div className="mt-4 h-2 bg-slate-100 rounded-full overflow-hidden">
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
            <p className="text-xs text-success mt-3 flex items-center gap-1 font-medium">
              <Zap size={12} /> {summary.total_bundled_savings} RON economisiți prin Temptation Bundling
            </p>
          )}
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6" style={{ marginTop: '3rem' }}>
        {/* Category Pie */}
        <div className="glass-card animate-fade-up" style={{ animationDelay: '400ms' }}>
          <h3 className="text-sm font-semibold text-slate-700 mb-4">Cheltuieli pe categorii</h3>
          {pieData.length > 0 ? (
            <div className="flex items-center gap-4">
              <div className="w-48 h-48">
                <ResponsiveContainer>
                  <PieChart>
                    <Pie data={pieData} cx="50%" cy="50%" innerRadius={50} outerRadius={75}
                      dataKey="value" paddingAngle={2} stroke="none">
                      {pieData.map((d, i) => <Cell key={i} fill={d.color} />)}
                    </Pie>
                    <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(val) => [`${val} RON`, '']} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="flex-1 space-y-2">
                {pieData.sort((a, b) => b.value - a.value).map(d => (
                  <div key={d.name} className="flex items-center gap-2 text-xs">
                    <div className="w-2.5 h-2.5 rounded-full" style={{ background: d.color }} />
                    <span className="text-dim flex-1">{d.name}</span>
                    <span className="font-semibold text-slate-700">{d.value} RON</span>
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
          <h3 className="text-sm font-semibold text-slate-700 mb-4">Evoluția Wellbeing Score</h3>
          {history.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <AreaChart data={history}>
                <defs>
                  <linearGradient id="scoreGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#FF6B00" stopOpacity={0.2} />
                    <stop offset="95%" stopColor="#FF6B00" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#F1F5F9" />
                <XAxis dataKey="date" tick={{ fill: '#94A3B8', fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis domain={[0, 100]} tick={{ fill: '#94A3B8', fontSize: 11 }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Area type="monotone" dataKey="score" stroke="#FF6B00" strokeWidth={2}
                  fill="url(#scoreGrad)" dot={{ fill: '#FF6B00', strokeWidth: 0, r: 3 }} />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-dim text-sm">Nu sunt date disponibile.</p>
          )}
        </div>
      </div>

      {/* Scatter Chart — Spending patterns */}
      {topCats.length > 0 && (
        <div className="glass-card animate-fade-up" style={{ animationDelay: '550ms', marginTop: '3rem' }}>
          <h3 className="text-sm font-semibold text-slate-700 mb-1 flex items-center gap-2">
            <Brain size={16} className="text-violet-500" /> Pattern cheltuieli — Zi vs. Sumă
          </h3>
          <p className="text-xs text-dim mb-4">Fiecare punct = o tranzacție. Identifică zilele cu cheltuieli mari.</p>
          <ResponsiveContainer width="100%" height={260}>
            <ScatterChart>
              <CartesianGrid strokeDasharray="3 3" stroke="#F1F5F9" />
              <XAxis type="number" dataKey="x" name="Ziua lunii" domain={[1, 31]}
                tick={{ fill: '#94A3B8', fontSize: 11 }} axisLine={false} tickLine={false}
                label={{ value: 'Ziua lunii', fill: '#94A3B8', fontSize: 11, dy: 16 }} />
              <YAxis type="number" dataKey="y" name="Sumă"
                tick={{ fill: '#94A3B8', fontSize: 11 }} axisLine={false} tickLine={false} />
              <ZAxis range={[40, 40]} />
              <Tooltip
                contentStyle={TOOLTIP_STYLE}
                cursor={{ strokeDasharray: '3 3', stroke: '#E2E8F0' }}
                formatter={(val, name) => [name === 'Sumă' ? `${val} RON` : val, name]}
              />
              <Legend wrapperStyle={{ fontSize: 11, paddingTop: 8 }} />
              {topCats.map(([cat, data]) => (
                <Scatter key={cat} name={CAT_LABELS[cat] || cat} data={data}
                  fill={CAT_COLORS[cat] || '#6C7080'} fillOpacity={0.75} />
              ))}
            </ScatterChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Triggers */}
      {triggers.length > 0 && (
        <div className="glass-card animate-fade-up" style={{ animationDelay: '600ms', marginTop: '3rem' }}>
          <h3 className="text-base font-semibold text-slate-700 mb-8 flex items-center justify-center gap-2">
            <AlertTriangle size={18} className="text-warning" /> Spending Insights
          </h3>
          <div className="flex flex-wrap justify-center gap-5">
            {triggers.map((t, i) => (
              <div key={i} className="bg-amber-50 rounded-2xl px-6 py-5 border border-amber-100 w-full max-w-md">
                <p className="text-sm text-slate-700 font-medium leading-relaxed break-words">{t.message}</p>
                <p className="text-xs text-amber-600 mt-3">
                  {t.type === 'weekday_trigger' ? '📅 Pattern zilnic' :
                   t.type === 'unplanned_high' ? '⚡ Cheltuieli impulsive' :
                   t.type === 'mood_spending' ? '😔 Corelație emoțională' : '💡 Insight'}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* World Events Insights */}
      {worldInsights && (
        <div className="glass-card animate-fade-up" style={{ animationDelay: '650ms', marginTop: '3rem' }}>
          <div className="flex items-center justify-between mb-5">
            <h3 className="text-base font-semibold text-slate-700 flex items-center gap-2">
              <Newspaper size={18} className="text-indigo-500" /> Ce se întâmplă în lume — Impact financiar
            </h3>
            <div className="flex items-center gap-2">
              {worldInsights.fomo_alert && (
                <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-red-50 text-red-600 border border-red-200 animate-pulse">
                  ⚠️ FOMO Alert
                </span>
              )}
              <span className={`text-xs font-semibold px-2.5 py-1 rounded-full border ${
                worldInsights.overall_context === 'favorabil'
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : worldInsights.overall_context === 'nefavorabil'
                  ? 'bg-red-50 text-red-700 border-red-200'
                  : 'bg-slate-50 text-slate-600 border-slate-200'
              }`}>
                Context {worldInsights.overall_context}
              </span>
              <button
                onClick={() => setShowAddNews(true)}
                className="flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-full bg-indigo-50 text-indigo-600 border border-indigo-200 hover:bg-indigo-100 transition-colors"
              >
                <Plus size={13} /> Adaugă știre
              </button>
            </div>
          </div>
          <p className="text-sm text-dim mb-5">{worldInsights.summary}</p>

          {/* Custom events */}
          {customEvents.length > 0 && (
            <div className="mb-5 space-y-3">
              <p className="text-xs font-bold text-indigo-600 uppercase tracking-wide">Știri adăugate de tine</p>
              {customEvents.map((ev) => (
                <div key={ev.idx} className={`rounded-2xl px-5 py-4 border flex items-start gap-4 ${
                  ev.impact === 'negative' ? 'bg-red-50 border-red-100' :
                  ev.impact === 'positive' ? 'bg-emerald-50 border-emerald-100' :
                  'bg-indigo-50 border-indigo-100'
                }`}>
                  <span className="text-lg shrink-0 mt-0.5">
                    {ev.impact === 'negative' ? '📉' : ev.impact === 'positive' ? '📈' : '📰'}
                  </span>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between gap-2 mb-1">
                      <p className="text-sm font-bold text-slate-700">{ev.title}</p>
                      <button onClick={() => deleteCustomNews(ev.idx)} className="shrink-0 p-1 rounded-lg hover:bg-red-100 text-red-400 hover:text-red-600 transition-colors">
                        <Trash2 size={14} />
                      </button>
                    </div>
                    {ev.financial_tip && <p className="text-sm text-slate-600">{ev.financial_tip}</p>}
                    <p className="text-xs text-dim mt-1">{ev.source}</p>
                  </div>
                </div>
              ))}
            </div>
          )}

          {worldInsights.personalized_tips?.length > 0 && (
            <div className="space-y-6">
              {worldInsights.personalized_tips.map((tip, i) => (
                <div key={i} className={`rounded-2xl px-5 py-4 border flex items-start gap-4 ${
                  tip.impact === 'negative' ? 'bg-red-50 border-red-100' :
                  tip.impact === 'positive' ? 'bg-emerald-50 border-emerald-100' :
                  'bg-indigo-50 border-indigo-100'
                }`}>
                  <span className="text-lg shrink-0 mt-0.5">
                    {tip.impact === 'negative' ? '📉' : tip.impact === 'positive' ? '📈' : '📊'}
                  </span>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between gap-2 mb-1.5">
                      <p className="text-sm font-bold text-slate-700">{tip.event_title}</p>
                      {tip.relevance_reason && (
                        <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-white border border-slate-200 text-slate-500 whitespace-nowrap shrink-0">
                          {tip.relevance_reason}
                        </span>
                      )}
                    </div>
                    <p className="text-sm text-slate-600">{tip.tip}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Modal: Adaugă știre custom */}
      {showAddNews && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4" style={{ background: 'rgba(0,0,0,0.5)' }}>
          <div className="bg-white rounded-3xl shadow-2xl w-full max-w-md p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-800">Adaugă știre personalizată</h3>
              <button onClick={() => setShowAddNews(false)} className="p-1.5 rounded-xl hover:bg-slate-100 text-slate-500"><XIcon size={18} /></button>
            </div>
            <form onSubmit={addCustomNews} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Titlu *</label>
                <input required value={addNewsForm.title} onChange={e => setAddNewsForm(f => ({ ...f, title: e.target.value }))}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:border-indigo-400" placeholder="ex: Prețul benzinei crește cu 10%" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Sursă</label>
                  <input value={addNewsForm.source} onChange={e => setAddNewsForm(f => ({ ...f, source: e.target.value }))}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:border-indigo-400" placeholder="ex: Digi24" />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Impact</label>
                  <select value={addNewsForm.impact} onChange={e => setAddNewsForm(f => ({ ...f, impact: e.target.value }))}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:border-indigo-400 bg-white">
                    <option value="positive">📈 Pozitiv</option>
                    <option value="negative">📉 Negativ</option>
                    <option value="neutral">📊 Neutru</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Categorie</label>
                <select value={addNewsForm.category} onChange={e => setAddNewsForm(f => ({ ...f, category: e.target.value }))}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:border-indigo-400 bg-white">
                  <option value="global">Global</option>
                  <option value="bnr">Politică monetară</option>
                  <option value="inflatie">Inflație</option>
                  <option value="energie">Energie</option>
                  <option value="job">Piața muncii</option>
                  <option value="retail">Retail & Oferte</option>
                  <option value="valuta">Curs valutar</option>
                  <option value="crypto">Crypto</option>
                  <option value="bursa">Bursă</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Sfat financiar</label>
                <textarea value={addNewsForm.financial_tip} onChange={e => setAddNewsForm(f => ({ ...f, financial_tip: e.target.value }))}
                  rows={2} className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:border-indigo-400 resize-none"
                  placeholder="Ce ar trebui să facă utilizatorul în legătură cu această știre?" />
              </div>
              <button type="submit" disabled={addingNews}
                className="w-full py-2.5 rounded-xl bg-indigo-600 text-white text-sm font-semibold hover:bg-indigo-700 transition-colors disabled:opacity-50">
                {addingNews ? 'Se adaugă...' : '+ Adaugă știre'}
              </button>
            </form>
          </div>
        </div>
      )}

      {/* ML Insights Row */}
      {(personality || forecast) && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6" style={{ marginTop: '3rem' }}>

          {/* Personality Card */}
          {personality && (
            <div className="glass-card animate-fade-up" style={{ animationDelay: '720ms' }}>
              <h3 className="text-sm font-semibold mb-4 flex items-center gap-2" style={{ color: 'var(--foreground)' }}>
                <UserCircle2 size={16} style={{ color: personality.color || 'var(--primary)' }} />
                Profilul tău de cheltuitor
              </h3>
              <div className="flex items-center gap-3 mb-4">
                <div>
                  <p className="font-bold text-base" style={{ color: personality.color || 'var(--foreground)' }}>{personality.name}</p>
                  <p className="text-xs mt-0.5" style={{ color: 'var(--muted-foreground)' }}>detectat prin K-Means ML</p>
                </div>
              </div>
              <p className="text-sm leading-relaxed mb-3" style={{ color: 'var(--foreground)' }}>{personality.description}</p>
              <div className="rounded-xl px-4 py-3" style={{ background: 'var(--accent)' }}>
                <p className="text-xs font-semibold mb-1" style={{ color: personality.color || 'var(--primary)' }}>Sfat personalizat</p>
                <p className="text-xs leading-relaxed" style={{ color: 'var(--foreground)' }}>{personality.tip}</p>
              </div>
            </div>
          )}

          {/* Forecast Card */}
          {forecast && forecast.historical.length > 0 && (() => {
            const lastHist = forecast.historical[forecast.historical.length - 1]
            const [lastM, lastY] = lastHist.label.split('/')
            const chartData = [
              ...forecast.historical.map(h => ({ label: h.label, actual: Math.round(h.amount) })),
              ...forecast.forecast.map(f => {
                const d = new Date(parseInt(lastY), parseInt(lastM) - 1 + f.month)
                const label = `${String(d.getMonth() + 1).padStart(2, '0')}/${d.getFullYear()}`
                return { label, projected: Math.round(f.projected_spending) }
              }),
            ]
            // bridge continuity
            if (chartData.length > forecast.historical.length)
              chartData[forecast.historical.length - 1].projected = chartData[forecast.historical.length].projected
            return (
              <div className="glass-card animate-fade-up" style={{ animationDelay: '760ms' }}>
                <h3 className="text-sm font-semibold mb-1 flex items-center gap-2" style={{ color: 'var(--foreground)' }}>
                  <LineChartIcon size={16} className="text-blue-500" />
                  Prognoză cheltuieli
                </h3>
                <p className="text-xs mb-4" style={{ color: 'var(--muted-foreground)' }}>Istoric + predicție Linear Regression</p>
                <ResponsiveContainer width="100%" height={160}>
                  <ComposedChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#F1F5F930" />
                    <XAxis dataKey="label" tick={{ fill: '#94A3B8', fontSize: 10 }} axisLine={false} tickLine={false} />
                    <YAxis tick={{ fill: '#94A3B8', fontSize: 10 }} axisLine={false} tickLine={false} width={45} />
                    <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(val, name) => [`${val} RON`, name === 'actual' ? 'Istoric' : 'Prognoză']} />
                    <Area type="monotone" dataKey="actual" stroke="var(--primary)" strokeWidth={2}
                      fill="var(--primary)" fillOpacity={0.15} dot={{ fill: 'var(--primary)', r: 3, strokeWidth: 0 }} />
                    <Line type="monotone" dataKey="projected" stroke="#3B82F6" strokeWidth={2}
                      strokeDasharray="5 4" dot={{ fill: '#3B82F6', r: 3, strokeWidth: 0 }} />
                    <ReferenceLine x={lastHist.label} stroke="#94A3B8" strokeDasharray="3 3" />
                  </ComposedChart>
                </ResponsiveContainer>
                <div className="flex items-center gap-4 mt-2">
                  <div className="flex items-center gap-1.5 text-xs" style={{ color: 'var(--muted-foreground)' }}>
                    <div className="w-3 h-0.5 rounded" style={{ background: 'var(--primary)' }} />
                    Istoric
                  </div>
                  <div className="flex items-center gap-1.5 text-xs" style={{ color: 'var(--muted-foreground)' }}>
                    <div className="w-4 border-t-2 border-dashed border-blue-400" />
                    Prognoză
                  </div>
                </div>
              </div>
            )
          })()}
        </div>
      )}

      {/* Recent Transactions */}
      <div className="glass-card animate-fade-up" style={{ animationDelay: '700ms', marginTop: '3rem' }}>
        <h3 className="text-base font-semibold text-slate-700 mb-5">Tranzacții recente</h3>
        <div className="space-y-2">
          {transactions.map(tx => (
            <div key={tx.id} className="flex items-center justify-between py-4 px-4 rounded-xl hover:bg-slate-50 transition-colors border border-transparent hover:border-slate-100">
              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-xl flex items-center justify-center text-sm font-bold"
                  style={{ background: `${CAT_COLORS[tx.category] || '#6C7080'}18`, color: CAT_COLORS[tx.category] || '#6C7080' }}>
                  {(CAT_LABELS[tx.category] || '?')[0]}
                </div>
                <div>
                  <p className="text-sm font-medium text-slate-800">{tx.description}</p>
                  <p className="text-xs text-dim">
                    {new Date(tx.date).toLocaleDateString('ro-RO', { day: 'numeric', month: 'short' })}
                    {!tx.is_planned && <span className="ml-2 text-amber-500 font-medium">● impulsivă</span>}
                  </p>
                </div>
              </div>
              <div className="text-right">
                <p className="text-sm font-bold text-slate-800">-{tx.amount} RON</p>
                {tx.bundled_savings > 0 && (
                  <p className="text-xs text-success font-medium">+{tx.bundled_savings} economii</p>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

