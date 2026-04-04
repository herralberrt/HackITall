import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { Eye, EyeOff } from 'lucide-react'
import robotImg from '../assets/paylo-logo.png'

const DEMO_PROFILES = [
  {
    email: 'demo_good@paylo.ro',
    label: 'Andrei — Economisitor',
    desc: 'disciplinat, sub buget',
    emoji: '✅',
    color: 'from-emerald-50 to-green-50 border-emerald-200 text-emerald-700',
    badge: 'bg-emerald-100 text-emerald-700',
  },
  {
    email: 'demo_neutral@paylo.ro',
    label: 'Ion — Echilibrat',
    desc: 'uneori devieri mici',
    emoji: '⚖️',
    color: 'from-blue-50 to-indigo-50 border-blue-200 text-blue-700',
    badge: 'bg-blue-100 text-blue-700',
  },
  {
    email: 'demo_bad@paylo.ro',
    label: 'Maria — Impulsivă',
    desc: 'mult peste buget',
    emoji: '🚨',
    color: 'from-red-50 to-orange-50 border-red-200 text-red-700',
    badge: 'bg-red-100 text-red-700',
  },
]

export default function Login() {
  const { login } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPw, setShowPw] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [demoLoading, setDemoLoading] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await login(email, password)
    } catch (err) {
      setError(err.response?.data?.detail || 'Email sau parolă incorectă')
    } finally {
      setLoading(false)
    }
  }

  const quickLogin = async (demoEmail) => {
    setError('')
    setDemoLoading(demoEmail)
    try {
      await login(demoEmail, 'demo123')
    } catch (err) {
      setError('Nu s-a putut conecta la contul demo')
    } finally {
      setDemoLoading(null)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-4" style={{ background: 'linear-gradient(135deg, #FFF7F0 0%, #F0F4F8 60%, #EEF2FF 100%)' }}>
      <div className="w-full max-w-md animate-fade-up">
        {/* Logo */}
        <div className="text-center mb-8">
          <img src={robotImg} alt="Paylo" className="w-20 h-20 object-contain mx-auto mb-4 rounded-2xl" />
          <h1 className="text-4xl font-bold">
            <span className="text-primary">Pay</span><span className="text-slate-800">lo</span>
          </h1>
          <p className="text-dim mt-2 text-sm">Financial Wellbeing Companion</p>
        </div>

        {/* Demo quick-login */}
        <div className="mb-5 space-y-2">
          <p className="text-center text-xs font-semibold text-slate-500 uppercase tracking-wide mb-3">Conturi demo — intră instant</p>
          {DEMO_PROFILES.map((p) => (
            <button
              key={p.email}
              onClick={() => quickLogin(p.email)}
              disabled={!!demoLoading}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-2xl border bg-gradient-to-r ${p.color} transition-all hover:shadow-md disabled:opacity-60`}
            >
              <span className="text-xl shrink-0">{p.emoji}</span>
              <div className="flex-1 text-left">
                <p className="text-sm font-bold leading-none">{p.label}</p>
                <p className="text-xs opacity-75 mt-0.5">{p.desc}</p>
              </div>
              {demoLoading === p.email ? (
                <div className="w-4 h-4 rounded-full border-2 border-current border-t-transparent animate-spin shrink-0" />
              ) : (
                <span className={`text-xs font-semibold px-2 py-0.5 rounded-full shrink-0 ${p.badge}`}>Quick login</span>
              )}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-3 mb-5">
          <div className="flex-1 h-px bg-slate-200" />
          <span className="text-xs text-slate-400 font-medium">sau cu email</span>
          <div className="flex-1 h-px bg-slate-200" />
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="glass-card space-y-5">
          <h2 className="text-xl font-bold text-slate-800 text-center">Bine ai revenit! 👋</h2>

          {error && (
            <div className="bg-red-50 border border-red-200 text-red-600 text-sm px-4 py-3 rounded-xl">
              {error}
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-2">Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="demo@paylo.ro"
              className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-primary focus:ring-2 focus:ring-orange-100 transition-all"
              required
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-2">Parolă</label>
            <div className="relative">
              <input
                type={showPw ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-primary focus:ring-2 focus:ring-orange-100 transition-all pr-12"
                required
              />
              <button
                type="button"
                onClick={() => setShowPw(!showPw)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-dim hover:text-slate-700 transition-colors"
              >
                {showPw ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-all shadow-md hover:shadow-lg disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? 'Se conectează...' : 'Conectare'}
          </button>

          <p className="text-center text-sm text-dim">
            Nu ai cont?{' '}
            <Link to="/register" className="text-primary hover:text-primary-hover font-semibold transition-colors">
              Înregistrare
            </Link>
          </p>
        </form>
      </div>
    </div>
  )
}
