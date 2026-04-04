import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { Eye, EyeOff, Target, Heart, Zap, Shield } from 'lucide-react'
import robotImg from '../assets/paylo-logo.png'

const GOAL_OPTIONS = [
  { value: 'save_more', label: 'Economisesc mai mult', desc: 'Vreau să pun bani deoparte' },
  { value: 'control_impulse', label: 'Control impulsuri', desc: 'Cheltuiesc impulsiv' },
  { value: 'track_spending', label: 'Urmăresc cheltuielile', desc: 'Vreau vizibilitate' },
  { value: 'reduce_stress', label: 'Reduc stresul financiar', desc: 'Banii îmi dau anxietate' },
]

const VALUES_OPTIONS = ['securitate', 'libertate', 'experiențe', 'familie', 'sănătate', 'carieră', 'divertisment', 'călătorii']
const TRIGGER_OPTIONS = ['oboseală', 'stres', 'plictiseală', 'tristețe', 'presiunea grupului', 'reduceri', 'FOMO', 'weekend']

export default function Register() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({
    full_name: '', email: '', password: '',
    monthly_budget: 4500, savings_goal: 800,
    main_goal: '', strict_level: 3,
    financial_values: [], stress_triggers: [],
  })
  const [step, setStep] = useState(1)
  const [showPw, setShowPw] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value })

  const toggleArr = (key, val) => {
    const arr = form[key]
    setForm({ ...form, [key]: arr.includes(val) ? arr.filter(v => v !== val) : [...arr, val] })
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    if (!form.full_name.trim() || !form.email.trim() || !form.password.trim()) {
      setError('Numele, emailul și parola sunt obligatorii.')
      return
    }
    if (form.password.length < 6) {
      setError('Parola trebuie să aibă minim 6 caractere.')
      return
    }
    setLoading(true)
    try {
      await register({
        ...form,
        monthly_budget: parseFloat(form.monthly_budget),
        savings_goal: parseFloat(form.savings_goal),
        financial_values: form.financial_values.join(','),
        stress_triggers: form.stress_triggers.join(','),
        strict_level: parseInt(form.strict_level),
      })
      navigate('/fomo')
    } catch (err) {
      const detail = err.response?.data?.detail
      if (Array.isArray(detail)) {
        setError(detail.map(d => d.msg).join(', '))
      } else {
        setError(detail || 'Eroare la înregistrare')
      }
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-4 py-8" style={{ background: 'linear-gradient(135deg, #FFF7F0 0%, #F0F4F8 60%, #EEF2FF 100%)' }}>
      <div className="w-full max-w-lg animate-fade-up">
        {/* Logo */}
        <div className="text-center mb-6">
          <h1 className="text-3xl font-bold">
            <span className="text-primary">Pay</span><span className="text-slate-800">lo</span>
          </h1>
          <p className="text-dim mt-1 text-sm">Înregistrare — Pasul {step} din 2</p>
        </div>

        {/* Progress */}
        <div className="flex gap-2 mb-6 px-1">
          {[1, 2].map(s => (
            <div key={s} className={`flex-1 h-1.5 rounded-full transition-all duration-500 ${s <= step ? 'bg-primary' : 'bg-slate-200'}`} />
          ))}
        </div>

        <form onSubmit={handleSubmit} className="glass-card space-y-5">
          {error && (
            <div className="bg-red-50 border border-red-200 text-red-600 text-sm px-4 py-3 rounded-xl">{error}</div>
          )}

          {step === 1 && (
            <>
              <h2 className="text-lg font-bold text-slate-800">Contul tău</h2>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">Nume complet</label>
                <input type="text" value={form.full_name} onChange={set('full_name')} placeholder="Alex Popescu"
                  className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-primary focus:ring-2 focus:ring-orange-100 transition-all" required />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">Email</label>
                <input type="email" value={form.email} onChange={set('email')} placeholder="alex@email.com"
                  className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-primary focus:ring-2 focus:ring-orange-100 transition-all" required />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">Parolă</label>
                <div className="relative">
                  <input type={showPw ? 'text' : 'password'} value={form.password} onChange={set('password')} placeholder="Minim 6 caractere"
                    className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-primary focus:ring-2 focus:ring-orange-100 transition-all pr-12" required />
                  <button type="button" onClick={() => setShowPw(!showPw)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-dim hover:text-slate-700 transition-colors">
                    {showPw ? <EyeOff size={18} /> : <Eye size={18} />}
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1.5">Buget lunar (RON)</label>
                  <input type="number" value={form.monthly_budget} onChange={set('monthly_budget')}
                    className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-800 focus:outline-none focus:border-primary focus:ring-2 focus:ring-orange-100 transition-all" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1.5">Obiectiv economii</label>
                  <input type="number" value={form.savings_goal} onChange={set('savings_goal')}
                    className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-800 focus:outline-none focus:border-primary focus:ring-2 focus:ring-orange-100 transition-all" />
                </div>
              </div>

              <button type="button" onClick={() => {
                  if (!form.full_name.trim()) { setError('Introduceți numele complet.'); return }
                  if (!form.email.trim()) { setError('Introduceți adresa de email.'); return }
                  if (!form.password.trim() || form.password.length < 6) { setError('Parola trebuie să aibă minim 6 caractere.'); return }
                  setError('')
                  setStep(2)
                }}
                className="w-full py-3 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-all shadow-md hover:shadow-lg">
                Continuă →
              </button>
            </>
          )}

          {step === 2 && (
            <>
              <h2 className="text-lg font-bold text-slate-800">Profilul tău financiar</h2>

              {/* Main goal */}
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2 flex items-center gap-2">
                   Care e obiectivul tău principal?
                </label>
                <div className="grid grid-cols-2 gap-2">
                  {GOAL_OPTIONS.map(g => (
                    <button key={g.value} type="button" onClick={() => setForm({ ...form, main_goal: g.value })}
                      className={`p-3 rounded-xl text-left text-sm transition-all border ${
                        form.main_goal === g.value
                          ? 'bg-orange-50 border-primary text-primary font-medium shadow-sm'
                          : 'bg-slate-50 border-slate-200 text-slate-600 hover:border-orange-200'
                      }`}>
                      <div className="font-medium">{g.label}</div>
                      <div className="text-xs text-dim mt-0.5">{g.desc}</div>
                    </button>
                  ))}
                </div>
              </div>

              {/* Financial values */}
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2 flex items-center gap-2">
                  Ce valorifici? (alege mai multe)
                </label>
                <div className="flex flex-wrap gap-2">
                  {VALUES_OPTIONS.map(v => (
                    <button key={v} type="button" onClick={() => toggleArr('financial_values', v)}
                      className={`px-3 py-1.5 rounded-full text-xs font-medium transition-all border ${
                        form.financial_values.includes(v)
                          ? 'bg-violet-50 border-violet-300 text-violet-700'
                          : 'bg-slate-50 border-slate-200 text-slate-500 hover:border-violet-200'
                      }`}>
                      {v}
                    </button>
                  ))}
                </div>
              </div>

              {/* Stress triggers */}
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2 flex items-center gap-2">
                  Ce te face să cheltuiești impulsiv?
                </label>
                <div className="flex flex-wrap gap-2">
                  {TRIGGER_OPTIONS.map(t => (
                    <button key={t} type="button" onClick={() => toggleArr('stress_triggers', t)}
                      className={`px-3 py-1.5 rounded-full text-xs font-medium transition-all border ${
                        form.stress_triggers.includes(t)
                          ? 'bg-amber-50 border-amber-300 text-amber-700'
                          : 'bg-slate-50 border-slate-200 text-slate-500 hover:border-amber-200'
                      }`}>
                      {t}
                    </button>
                  ))}
                </div>
              </div>

              {/* Strict level */}
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2 flex items-center gap-2">
                  Cât de strict vrei să fii? {' '}
                  <span className="text-primary font-semibold">{form.strict_level}/5</span>
                </label>
                <input type="range" min={1} max={5} value={form.strict_level}
                  onChange={e => setForm({ ...form, strict_level: e.target.value })}
                  className="w-full h-2 rounded-full appearance-none cursor-pointer accent-primary"
                  style={{ background: `linear-gradient(to right, #FF6B00 ${((form.strict_level-1)/4)*100}%, #E2E8F0 ${((form.strict_level-1)/4)*100}%)` }} />
                <div className="flex justify-between text-xs text-dim mt-1">
                  <span>Relaxat</span>
                  <span>Centrat</span>
                  <span>Strict</span>
                </div>
              </div>

              <div className="flex gap-3">
                <button type="button" onClick={() => setStep(1)}
                  className="flex-1 py-3 bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold rounded-xl transition-all">
                  ← Înapoi
                </button>
                <button type="submit" disabled={loading}
                  className="flex-1 py-3 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-all shadow-md hover:shadow-lg disabled:opacity-50">
                  {loading ? 'Se creează...' : 'Creează cont'}
                </button>
              </div>
            </>
          )}

          <p className="text-center text-sm text-dim">
            Ai deja cont?{' '}
            <Link to="/login" className="text-primary hover:text-primary-hover font-semibold transition-colors">
              Conectare
            </Link>
          </p>
        </form>
      </div>
    </div>
  )
}
