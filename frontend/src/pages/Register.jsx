import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { Flame, Eye, EyeOff } from 'lucide-react'

export default function Register() {
  const { register } = useAuth()
  const [form, setForm] = useState({
    full_name: '', email: '', password: '',
    monthly_budget: 4500, savings_goal: 800,
  })
  const [showPw, setShowPw] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value })

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await register({
        ...form,
        monthly_budget: parseFloat(form.monthly_budget),
        savings_goal: parseFloat(form.savings_goal),
      })
    } catch (err) {
      setError(err.response?.data?.detail || 'Eroare la înregistrare')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-4" style={{ background: 'radial-gradient(ellipse at top, #1a1520 0%, #0B0D11 70%)' }}>
      <div className="w-full max-w-md animate-fade-up">
        <div className="text-center mb-8">
          <div className="w-14 h-14 rounded-2xl bg-primary mx-auto flex items-center justify-center mb-4 pulse-glow">
            <Flame size={28} className="text-white" />
          </div>
          <h1 className="text-3xl font-bold">
            <span className="text-primary">Fin</span>Well
          </h1>
          <p className="text-dim mt-2">Începe călătoria spre echilibru financiar</p>
        </div>

        <form onSubmit={handleSubmit} className="glass-card space-y-4">
          <h2 className="text-xl font-semibold text-center mb-2">Creează cont</h2>

          {error && (
            <div className="bg-danger/10 border border-danger/20 text-danger text-sm px-4 py-3 rounded-xl">{error}</div>
          )}

          <div>
            <label className="block text-sm font-medium text-dim mb-1.5">Nume complet</label>
            <input type="text" value={form.full_name} onChange={set('full_name')} placeholder="Alex Popescu"
              className="w-full px-4 py-3 bg-surface-hover border border-edge rounded-xl text-white placeholder:text-subtle focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary/30 transition-all" required />
          </div>

          <div>
            <label className="block text-sm font-medium text-dim mb-1.5">Email</label>
            <input type="email" value={form.email} onChange={set('email')} placeholder="alex@email.com"
              className="w-full px-4 py-3 bg-surface-hover border border-edge rounded-xl text-white placeholder:text-subtle focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary/30 transition-all" required />
          </div>

          <div>
            <label className="block text-sm font-medium text-dim mb-1.5">Parolă</label>
            <div className="relative">
              <input type={showPw ? 'text' : 'password'} value={form.password} onChange={set('password')} placeholder="••••••••"
                className="w-full px-4 py-3 bg-surface-hover border border-edge rounded-xl text-white placeholder:text-subtle focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary/30 transition-all pr-12" required />
              <button type="button" onClick={() => setShowPw(!showPw)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-dim hover:text-white transition-colors">
                {showPw ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm font-medium text-dim mb-1.5">Buget lunar (RON)</label>
              <input type="number" value={form.monthly_budget} onChange={set('monthly_budget')}
                className="w-full px-4 py-3 bg-surface-hover border border-edge rounded-xl text-white focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary/30 transition-all" />
            </div>
            <div>
              <label className="block text-sm font-medium text-dim mb-1.5">Obiectiv economii</label>
              <input type="number" value={form.savings_goal} onChange={set('savings_goal')}
                className="w-full px-4 py-3 bg-surface-hover border border-edge rounded-xl text-white focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary/30 transition-all" />
            </div>
          </div>

          <button type="submit" disabled={loading}
            className="w-full py-3 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-all disabled:opacity-50 mt-2">
            {loading ? 'Se creează...' : 'Creează cont'}
          </button>

          <p className="text-center text-sm text-dim">
            Ai deja cont?{' '}
            <Link to="/login" className="text-primary hover:text-primary-hover font-medium transition-colors">
              Conectare
            </Link>
          </p>
        </form>
      </div>
    </div>
  )
}
