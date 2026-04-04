import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { Flame, Eye, EyeOff } from 'lucide-react'

export default function Login() {
  const { login } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPw, setShowPw] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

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

  return (
    <div className="min-h-screen flex items-center justify-center p-4" style={{ background: 'radial-gradient(ellipse at top, #1a1520 0%, #0B0D11 70%)' }}>
      <div className="w-full max-w-md animate-fade-up">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="w-14 h-14 rounded-2xl bg-primary mx-auto flex items-center justify-center mb-4 pulse-glow">
            <Flame size={28} className="text-white" />
          </div>
          <h1 className="text-3xl font-bold">
            <span className="text-primary">Fin</span>Well
          </h1>
          <p className="text-dim mt-2">Financial Wellbeing Companion</p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="glass-card space-y-5">
          <h2 className="text-xl font-semibold text-center">Bine ai revenit!</h2>

          {error && (
            <div className="bg-danger/10 border border-danger/20 text-danger text-sm px-4 py-3 rounded-xl">
              {error}
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-dim mb-2">Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="demo@finwell.ro"
              className="w-full px-4 py-3 bg-surface-hover border border-edge rounded-xl text-white placeholder:text-subtle focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary/30 transition-all"
              required
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-dim mb-2">Parolă</label>
            <div className="relative">
              <input
                type={showPw ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full px-4 py-3 bg-surface-hover border border-edge rounded-xl text-white placeholder:text-subtle focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary/30 transition-all pr-12"
                required
              />
              <button
                type="button"
                onClick={() => setShowPw(!showPw)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-dim hover:text-white transition-colors"
              >
                {showPw ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-all disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? 'Se conectează...' : 'Conectare'}
          </button>

          <p className="text-center text-sm text-dim">
            Nu ai cont?{' '}
            <Link to="/register" className="text-primary hover:text-primary-hover font-medium transition-colors">
              Înregistrare
            </Link>
          </p>
        </form>

        <p className="text-center text-xs text-subtle mt-6">
          Demo: demo@finwell.ro / demo123
        </p>
      </div>
    </div>
  )
}
