import { useState, useEffect } from 'react'
import api from '../services/api'
import { Plus, X } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import {
  ScatterChart, Scatter, XAxis, YAxis, ZAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer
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
const MOODS = [
  { value: 'great', emoji: '😄', label: 'Excelent' },
  { value: 'good', emoji: '🙂', label: 'Bine' },
  { value: 'neutral', emoji: '😐', label: 'Neutru' },
  { value: 'bad', emoji: '😟', label: 'Rău' },
  { value: 'terrible', emoji: '😫', label: 'Groaznic' },
]

const TOOLTIP_STYLE = {
  background: '#FFFFFF', border: '1px solid #E2E8F0',
  borderRadius: 12, color: '#0F172A',
  boxShadow: '0 4px 12px rgba(0,0,0,0.1)', fontSize: 12,
}

export default function Transactions() {
  const { triggerRefresh } = useAuth()
  const [transactions, setTransactions] = useState([])
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [filterCat, setFilterCat] = useState('')
  const [form, setForm] = useState({
    description: '', amount: '', category: '',
    mood: '', is_planned: true, force_now: false,
  })
  const [submitting, setSubmitting] = useState(false)
  const [feedback, setFeedback] = useState(null)

  useEffect(() => { load() }, [])

  const load = async () => {
    try {
      const { data } = await api.get('/transactions/?limit=100')
      setTransactions(data)
    } catch (err) { console.error(err) }
    finally { setLoading(false) }
  }

  const submit = async (e) => {
    e.preventDefault()
    setSubmitting(true)
    try {
      const { data } = await api.post('/transactions/', {
        ...form, amount: parseFloat(form.amount),
        category: form.category || null, mood: form.mood || null,
      })
      setFeedback(data)
      setShowForm(false)
      setForm({ description: '', amount: '', category: '', mood: '', is_planned: true, force_now: false })
      load()
      triggerRefresh()
    } catch (err) { console.error(err) }
    finally { setSubmitting(false) }
  }

  const filtered = filterCat ? transactions.filter(t => t.category === filterCat) : transactions

  // Build scatter data by category
  const scatterByCat = {}
  transactions.forEach(tx => {
    const cat = tx.category || 'other'
    if (!scatterByCat[cat]) scatterByCat[cat] = []
    const d = new Date(tx.date)
    scatterByCat[cat].push({ x: d.getDate(), y: Math.round(tx.amount), z: 1 })
  })
  const topCats = Object.entries(scatterByCat).sort((a, b) => b[1].length - a[1].length).slice(0, 5)

  if (loading) {
    return <div className="flex items-center justify-center h-96">
      <div className="w-10 h-10 border-3 border-primary border-t-transparent rounded-full animate-spin" />
    </div>
  }

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-center animate-fade-up">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-slate-800">Tranzacții</h1>
          <p className="text-dim mt-1">{transactions.length} tranzacții înregistrate</p>
        </div>
      </div>

      {/* Feedback */}
      {feedback && (
        <div className={`glass-card animate-fade-up ${feedback.status === 'pending' ? 'border-amber-200 bg-amber-50' : 'border-emerald-200 bg-emerald-50'}`}>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-slate-800">{feedback.message}</p>
              {feedback.bundled_savings > 0 && (
                <p className="text-sm text-success mt-1 font-medium">⚡ Temptation Bundling: +{feedback.bundled_savings} RON economisiți automat</p>
              )}
            </div>
            <button onClick={() => setFeedback(null)} className="text-dim hover:text-slate-700"><X size={18} /></button>
          </div>
        </div>
      )}

      {/* Scatter Chart */}
      {topCats.length > 0 && (
        <div className="glass-card animate-fade-up" style={{ animationDelay: '100ms', marginBottom: '1.5rem' }}>
          <h3 className="text-sm font-semibold text-slate-700 mb-1">Distribuția cheltuielilor — Zi vs. Sumă</h3>
          <p className="text-xs text-dim mb-4">Fiecare punct = o tranzacție. Identifică zilele cu cheltuieli mari.</p>
          <ResponsiveContainer width="100%" height={240}>
            <ScatterChart>
              <CartesianGrid strokeDasharray="3 3" stroke="#CBD5E1" />
              <XAxis type="number" dataKey="x" name="Ziua lunii" domain={[1, 31]}
                tick={{ fill: '#94A3B8', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis type="number" dataKey="y" name="Sumă (RON)"
                tick={{ fill: '#94A3B8', fontSize: 11 }} axisLine={false} tickLine={false} />
              <ZAxis range={[40, 40]} />
              <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ strokeDasharray: '3 3', stroke: '#E2E8F0' }}
                formatter={(val, name) => [name === 'Sumă (RON)' ? `${val} RON` : val, name]} />
              <Legend wrapperStyle={{ fontSize: 11, paddingTop: 8 }} />
              {topCats.map(([cat, data]) => (
                <Scatter key={cat} name={CAT_LABELS[cat] || cat} data={data}
                  fill={CAT_COLORS[cat] || '#6C7080'} fillOpacity={0.75} />
              ))}
            </ScatterChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Add Button */}
      <div className="flex justify-center py-8 mt-6 animate-fade-up" style={{ animationDelay: '150ms' }}>
        <button onClick={() => setShowForm(true)}
          className="flex items-center gap-3 px-10 py-4 bg-primary hover:bg-primary-hover text-white font-semibold rounded-2xl transition-all shadow-md hover:shadow-lg text-base">
          <Plus size={20} /> Adaugă tranzacție
        </button>
      </div>

      {/* Filter */}
      <div className="flex gap-3 flex-wrap justify-center mb-6 animate-fade-up" style={{ animationDelay: '200ms', marginTop: '3rem' }}>
        <button onClick={() => setFilterCat('')}
          className={`px-6 py-3 rounded-xl text-sm font-semibold transition-all ${!filterCat ? 'bg-primary text-white shadow-sm' : 'bg-white text-dim hover:text-slate-700 border border-slate-200'}`}>
          Toate
        </button>
        {Object.entries(CAT_LABELS).map(([key, label]) => (
          <button key={key} onClick={() => setFilterCat(key)}
            className={`px-6 py-3 rounded-xl text-sm font-semibold transition-all border ${filterCat === key ? 'text-white shadow-sm border-transparent' : 'bg-white text-dim hover:text-slate-700 border-slate-200'}`}
            style={filterCat === key ? { background: CAT_COLORS[key] } : {}}>
            {label}
          </button>
        ))}
      </div>

      {/* Transaction List */}
      <div className="glass-card animate-fade-up" style={{ animationDelay: '250ms', marginTop: '1.5rem' }}>
        <div className="divide-y divide-slate-100">
          {filtered.map(tx => (
            <div key={tx.id} className="flex items-center justify-between py-6 px-6 hover:bg-slate-50 transition-colors first:rounded-t-xl last:rounded-b-xl">
              <div className="flex items-center gap-4">
                <div className="w-12 h-12 rounded-2xl flex items-center justify-center text-base font-bold"
                  style={{ background: `${CAT_COLORS[tx.category] || '#6C7080'}15`, color: CAT_COLORS[tx.category] || '#6C7080' }}>
                  {(CAT_LABELS[tx.category] || '?')[0]}
                </div>
                <div>
                  <p className="text-sm font-semibold text-slate-800">{tx.description}</p>
                  <div className="flex items-center gap-2 mt-0.5">
                    <span className="text-xs text-dim">
                      {new Date(tx.date).toLocaleDateString('ro-RO', { day: 'numeric', month: 'short', year: 'numeric' })}
                    </span>
                    <span className="text-xs px-2 py-0.5 rounded-full bg-slate-100 text-slate-500">
                      {CAT_LABELS[tx.category] || tx.category}
                    </span>
                    {!tx.is_planned && (
                      <span className="text-xs px-2 py-0.5 rounded-full bg-amber-50 text-amber-600 font-medium border border-amber-100">impulsivă</span>
                    )}
                    {tx.mood && (
                      <span className="text-xs">{MOODS.find(m => m.value === tx.mood)?.emoji}</span>
                    )}
                  </div>
                </div>
              </div>
              <div className="text-right">
                <p className="text-sm font-bold text-slate-800">-{tx.amount.toFixed(2)} RON</p>
                {tx.bundled_savings > 0 && (
                  <p className="text-xs text-success font-medium">+{tx.bundled_savings} auto-save</p>
                )}
              </div>
            </div>
          ))}
          {filtered.length === 0 && (
            <p className="text-center text-dim py-8">Nu sunt tranzacții în această categorie.</p>
          )}
        </div>
      </div>

      {/* Add Transaction Modal */}
      {showForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div className="absolute inset-0 bg-black/40 backdrop-blur-sm" onClick={() => setShowForm(false)} />
          <form onSubmit={submit} className="relative bg-white rounded-3xl shadow-2xl w-full max-w-xl space-y-6 z-10 animate-fade-up border border-slate-100" style={{ padding: '3rem' }}>
            <div className="flex items-center justify-between">
              <h3 className="text-xl font-bold text-slate-800">Adaugă tranzacție</h3>
              <button type="button" onClick={() => setShowForm(false)} className="text-dim hover:text-slate-700 p-2 hover:bg-slate-100 rounded-xl transition-all"><X size={20} /></button>
            </div>

            <div>
              <label className="block text-sm font-semibold text-slate-600 mb-2">Descriere</label>
              <input type="text" value={form.description} onChange={e => setForm({...form, description: e.target.value})}
                placeholder="ex: Kaufland cumpărături" required
                className="w-full px-4 py-3.5 bg-slate-50 border border-slate-200 rounded-2xl text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-primary focus:ring-2 focus:ring-orange-100 transition-all" />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-semibold text-slate-600 mb-2">Sumă (RON)</label>
                <input type="number" step="0.01" value={form.amount} onChange={e => setForm({...form, amount: e.target.value})} required
                  className="w-full px-4 py-3.5 bg-slate-50 border border-slate-200 rounded-2xl text-slate-800 focus:outline-none focus:border-primary focus:ring-2 focus:ring-orange-100 transition-all" />
              </div>
              <div>
                <label className="block text-sm font-semibold text-slate-600 mb-2">Categorie</label>
                <select value={form.category} onChange={e => setForm({...form, category: e.target.value})}
                  className="w-full px-4 py-3.5 bg-slate-50 border border-slate-200 rounded-2xl text-slate-800 focus:outline-none focus:border-primary transition-all appearance-none">
                  <option value="">Auto-detect</option>
                  {Object.entries(CAT_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                </select>
              </div>
            </div>

            <div>
              <label className="block text-sm font-semibold text-slate-600 mb-3">Cum te simți?</label>
              <div className="flex gap-3">
                {MOODS.map(m => (
                  <button key={m.value} type="button" onClick={() => setForm({...form, mood: m.value})}
                    className={`flex-1 py-3 rounded-2xl text-xl transition-all border-2 ${form.mood === m.value ? 'bg-orange-50 ring-2 ring-primary border-primary scale-105' : 'bg-slate-50 border-slate-200 hover:border-slate-300 hover:bg-slate-100'}`}>
                    {m.emoji}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex items-center gap-3 bg-slate-50 rounded-2xl px-4 py-3">
              <label className="flex items-center gap-3 cursor-pointer w-full">
                <input type="checkbox" checked={form.is_planned} onChange={e => setForm({...form, is_planned: e.target.checked})}
                  className="w-4 h-4 rounded accent-primary" />
                <span className="text-sm font-medium text-slate-700">Cheltuială planificată</span>
              </label>
            </div>

            {!form.is_planned && parseFloat(form.amount) > 50 && (
              <div className="bg-amber-50 border border-amber-200 rounded-xl px-4 py-3">
                <p className="text-sm text-amber-800 font-semibold">⏳ 24h Enforcer activ</p>
                <p className="text-xs text-amber-700 mt-1">Cheltuielile impulsive peste 50 RON sunt amânate 24h. Vrei să forțezi?</p>
                <label className="flex items-center gap-2 mt-2 cursor-pointer">
                  <input type="checkbox" checked={form.force_now} onChange={e => setForm({...form, force_now: e.target.checked})}
                    className="w-4 h-4 rounded accent-warning" />
                  <span className="text-xs text-amber-700 font-medium">Confirmă acum (fără așteptare)</span>
                </label>
              </div>
            )}

            <button type="submit" disabled={submitting}
              className="w-full py-4 bg-primary hover:bg-primary-hover text-white font-semibold rounded-2xl transition-all shadow-md hover:shadow-lg disabled:opacity-50 text-base">
              {submitting ? 'Se adaugă...' : 'Adaugă tranzacție'}
            </button>
          </form>
        </div>
      )}
    </div>
  )
}
