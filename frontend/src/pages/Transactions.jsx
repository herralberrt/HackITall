import { useState, useEffect } from 'react'
import api from '../services/api'
import { Plus, Filter, X, ArrowUpDown } from 'lucide-react'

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

export default function Transactions() {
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
        ...form,
        amount: parseFloat(form.amount),
        category: form.category || null,
        mood: form.mood || null,
      })
      setFeedback(data)
      setShowForm(false)
      setForm({ description: '', amount: '', category: '', mood: '', is_planned: true, force_now: false })
      load()
    } catch (err) { console.error(err) }
    finally { setSubmitting(false) }
  }

  const filtered = filterCat
    ? transactions.filter(t => t.category === filterCat)
    : transactions

  if (loading) {
    return <div className="flex items-center justify-center h-96">
      <div className="w-10 h-10 border-3 border-primary border-t-transparent rounded-full animate-spin" />
    </div>
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between animate-fade-up">
        <div>
          <h1 className="text-2xl font-bold text-white">Tranzacții</h1>
          <p className="text-dim mt-1">{transactions.length} tranzacții înregistrate</p>
        </div>
        <button onClick={() => setShowForm(true)}
          className="flex items-center gap-2 px-5 py-2.5 bg-primary hover:bg-primary-hover text-white font-medium rounded-xl transition-all text-sm">
          <Plus size={18} /> Adaugă
        </button>
      </div>

      {/* Feedback */}
      {feedback && (
        <div className={`glass-card animate-fade-up ${feedback.status === 'pending' ? 'border-warning/30' : 'border-success/30'}`}>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-white">{feedback.message}</p>
              {feedback.bundled_savings > 0 && (
                <p className="text-sm text-success mt-1">⚡ Temptation Bundling: +{feedback.bundled_savings} RON economisiți automat</p>
              )}
            </div>
            <button onClick={() => setFeedback(null)} className="text-dim hover:text-white"><X size={18} /></button>
          </div>
        </div>
      )}

      {/* Filter */}
      <div className="flex gap-2 flex-wrap animate-fade-up" style={{ animationDelay: '100ms' }}>
        <button onClick={() => setFilterCat('')}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${!filterCat ? 'bg-primary text-white' : 'bg-surface text-dim hover:text-white'}`}>
          Toate
        </button>
        {Object.entries(CAT_LABELS).map(([key, label]) => (
          <button key={key} onClick={() => setFilterCat(key)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${filterCat === key ? 'text-white' : 'bg-surface text-dim hover:text-white'}`}
            style={filterCat === key ? { background: CAT_COLORS[key] } : {}}>
            {label}
          </button>
        ))}
      </div>

      {/* Transaction List */}
      <div className="glass-card animate-fade-up" style={{ animationDelay: '200ms' }}>
        <div className="space-y-1">
          {filtered.map(tx => (
            <div key={tx.id} className="flex items-center justify-between py-3 px-3 rounded-xl hover:bg-surface-hover/50 transition-colors group">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl flex items-center justify-center text-sm font-medium"
                  style={{ background: `${CAT_COLORS[tx.category] || '#6C7080'}15`, color: CAT_COLORS[tx.category] || '#6C7080' }}>
                  {(CAT_LABELS[tx.category] || '?')[0]}
                </div>
                <div>
                  <p className="text-sm font-medium text-white">{tx.description}</p>
                  <div className="flex items-center gap-2 mt-0.5">
                    <span className="text-xs text-dim">
                      {new Date(tx.date).toLocaleDateString('ro-RO', { day: 'numeric', month: 'short', year: 'numeric' })}
                    </span>
                    <span className="text-xs px-2 py-0.5 rounded-full bg-surface-hover text-dim">
                      {CAT_LABELS[tx.category] || tx.category}
                    </span>
                    {!tx.is_planned && (
                      <span className="text-xs px-2 py-0.5 rounded-full bg-warning/10 text-warning">impulsivă</span>
                    )}
                    {tx.mood && (
                      <span className="text-xs">{MOODS.find(m => m.value === tx.mood)?.emoji}</span>
                    )}
                  </div>
                </div>
              </div>
              <div className="text-right">
                <p className="text-sm font-semibold text-white">-{tx.amount.toFixed(2)} RON</p>
                {tx.bundled_savings > 0 && (
                  <p className="text-xs text-success">+{tx.bundled_savings} auto-save</p>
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
          <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={() => setShowForm(false)} />
          <form onSubmit={submit} className="relative glass-card w-full max-w-md space-y-4 z-10 animate-fade-up">
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-lg font-semibold text-white">Adaugă tranzacție</h3>
              <button type="button" onClick={() => setShowForm(false)} className="text-dim hover:text-white"><X size={20} /></button>
            </div>

            <div>
              <label className="block text-sm text-dim mb-1.5">Descriere</label>
              <input type="text" value={form.description} onChange={e => setForm({...form, description: e.target.value})}
                placeholder="ex: Kaufland cumpărături" required
                className="w-full px-4 py-3 bg-surface-hover border border-edge rounded-xl text-white placeholder:text-subtle focus:outline-none focus:border-primary transition-all" />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-sm text-dim mb-1.5">Sumă (RON)</label>
                <input type="number" step="0.01" value={form.amount} onChange={e => setForm({...form, amount: e.target.value})} required
                  className="w-full px-4 py-3 bg-surface-hover border border-edge rounded-xl text-white focus:outline-none focus:border-primary transition-all" />
              </div>
              <div>
                <label className="block text-sm text-dim mb-1.5">Categorie</label>
                <select value={form.category} onChange={e => setForm({...form, category: e.target.value})}
                  className="w-full px-4 py-3 bg-surface-hover border border-edge rounded-xl text-white focus:outline-none focus:border-primary transition-all appearance-none">
                  <option value="">Auto-detect</option>
                  {Object.entries(CAT_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                </select>
              </div>
            </div>

            <div>
              <label className="block text-sm text-dim mb-2">Cum te simți?</label>
              <div className="flex gap-2">
                {MOODS.map(m => (
                  <button key={m.value} type="button" onClick={() => setForm({...form, mood: m.value})}
                    className={`flex-1 py-2 rounded-xl text-lg transition-all ${form.mood === m.value ? 'bg-primary/20 ring-1 ring-primary' : 'bg-surface-hover hover:bg-surface-hover/80'}`}>
                    {m.emoji}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex items-center gap-4">
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" checked={form.is_planned} onChange={e => setForm({...form, is_planned: e.target.checked})}
                  className="w-4 h-4 rounded accent-primary" />
                <span className="text-sm text-dim">Cheltuială planificată</span>
              </label>
            </div>

            {!form.is_planned && parseFloat(form.amount) > 50 && (
              <div className="bg-warning/10 border border-warning/20 rounded-xl px-4 py-3">
                <p className="text-sm text-warning font-medium">⏳ 24h Enforcer activ</p>
                <p className="text-xs text-dim mt-1">Cheltuielile impulsive peste 50 RON sunt amânate 24h. Vrei să forțezi?</p>
                <label className="flex items-center gap-2 mt-2 cursor-pointer">
                  <input type="checkbox" checked={form.force_now} onChange={e => setForm({...form, force_now: e.target.checked})}
                    className="w-4 h-4 rounded accent-warning" />
                  <span className="text-xs text-warning">Confirmă acum (fără așteptare)</span>
                </label>
              </div>
            )}

            <button type="submit" disabled={submitting}
              className="w-full py-3 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-all disabled:opacity-50">
              {submitting ? 'Se adaugă...' : 'Adaugă tranzacție'}
            </button>
          </form>
        </div>
      )}
    </div>
  )
}
