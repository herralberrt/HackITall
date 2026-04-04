import { useState } from 'react'
import api from '../services/api'
import { TrendingUp, TrendingDown, Target, Sparkles } from 'lucide-react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine, Area, AreaChart
} from 'recharts'

export default function Simulate() {
  const [months, setMonths] = useState(6)
  const [reduction, setReduction] = useState(0)
  const [extraIncome, setExtraIncome] = useState(0)
  const [extraExpenses, setExtraExpenses] = useState(0)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [compared, setCompared] = useState(null)
  const [dragging, setDragging] = useState(null) // 'months' | 'reduction' | 'extra' | null

  const run = async () => {
    setLoading(true)
    try {
      const { data } = await api.post('/simulate/', {
        months, reduction_pct: reduction, extra_income: extraIncome, extra_expenses: extraExpenses,
      })
      setResult(data)

      // Also run baseline for comparison
      if (reduction > 0 || extraIncome > 0 || extraExpenses > 0) {
        const { data: baseline } = await api.post('/simulate/', {
          months, reduction_pct: 0, extra_income: 0, extra_expenses: 0,
        })
        setCompared(baseline)
      } else {
        setCompared(null)
      }
    } catch (err) { console.error(err) }
    finally { setLoading(false) }
  }

  const chartData = result?.projection?.map((p, i) => ({
    name: `Luna ${p.month}`,
    savings: p.cumulative_savings,
    spending: p.projected_spending,
    baseline: compared?.projection?.[i]?.cumulative_savings || null,
  })) || []

  return (
    <div className="space-y-10">
      <div className="animate-fade-up text-center">
        <h1 className="text-2xl font-bold text-slate-800">Simulări financiare</h1>
        <p className="text-dim mt-1">Ce se întâmplă dacă...?</p>
      </div>

      {/* Controls */}
      <div className="glass-card animate-fade-up space-y-6 overflow-hidden" style={{ animationDelay: '100ms' }}>
        <h3 className="text-sm font-semibold text-slate-700 flex items-center gap-2">
          <Sparkles size={16} className="text-primary" /> Configurează simularea
        </h3>

        <div className="space-y-5">
          <div>
            <div className="flex justify-between text-sm mb-4">
              <span className="text-dim">Perioada simulată</span>
            </div>
            <div className="relative pt-1">
              {dragging === 'months' && (
                <div className="absolute -top-5 text-xs font-bold text-primary px-1.5 py-0.5 bg-orange-50 rounded-md border border-orange-200 -translate-x-1/2 pointer-events-none"
                  style={{ left: `calc(${(months-1)/23*100}% + (8px - ${(months-1)/23*100}*.16px))` }}>
                  {months} luni
                </div>
              )}
              <input type="range" min={1} max={24} value={months}
                onChange={e => setMonths(+e.target.value)}
                onMouseDown={() => setDragging('months')} onMouseUp={() => setDragging(null)}
                onTouchStart={() => setDragging('months')} onTouchEnd={() => setDragging(null)}
                className="w-full h-2 rounded-full appearance-none cursor-pointer accent-primary"
                style={{ background: `linear-gradient(to right, #FF6B00 ${((months-1)/23)*100}%, #E2E8F0 ${((months-1)/23)*100}%)` }} />
            </div>
          </div>

          <div>
            <div className="flex justify-between text-sm mb-4">
              <span className="text-dim">Reducere cheltuieli</span>
            </div>
            <div className="relative pt-1">
              {dragging === 'reduction' && (
                <div className="absolute -top-5 text-xs font-bold text-primary px-1.5 py-0.5 bg-orange-50 rounded-md border border-orange-200 -translate-x-1/2 pointer-events-none"
                  style={{ left: `calc(${(reduction/50)*100}% + (8px - ${(reduction/50)*100}*.16px))` }}>
                  {reduction}%
                </div>
              )}
              <input type="range" min={0} max={50} value={reduction}
                onChange={e => setReduction(+e.target.value)}
                onMouseDown={() => setDragging('reduction')} onMouseUp={() => setDragging(null)}
                onTouchStart={() => setDragging('reduction')} onTouchEnd={() => setDragging(null)}
                className="w-full h-2 rounded-full appearance-none cursor-pointer accent-primary"
                style={{ background: `linear-gradient(to right, #FF6B00 ${(reduction/50)*100}%, #E2E8F0 ${(reduction/50)*100}%)` }} />
            </div>
          </div>

          <div>
            <div className="flex justify-between text-sm mb-4">
              <span className="text-dim">Cheltuieli extra lunare</span>
            </div>
            <div className="relative pt-1">
              {dragging === 'expenses' && (
                <div className="absolute -top-5 text-xs font-bold text-red-500 px-1.5 py-0.5 bg-red-50 rounded-md border border-red-200 -translate-x-1/2 pointer-events-none"
                  style={{ left: `calc(${(extraExpenses/3000)*100}% + (8px - ${(extraExpenses/3000)*100}*.16px))` }}>
                  {extraExpenses} RON
                </div>
              )}
              <input type="range" min={0} max={3000} step={100} value={extraExpenses}
                onChange={e => setExtraExpenses(+e.target.value)}
                onMouseDown={() => setDragging('expenses')} onMouseUp={() => setDragging(null)}
                onTouchStart={() => setDragging('expenses')} onTouchEnd={() => setDragging(null)}
                className="w-full h-2 rounded-full appearance-none cursor-pointer"
                style={{ background: `linear-gradient(to right, #EF4444 ${(extraExpenses/3000)*100}%, #E2E8F0 ${(extraExpenses/3000)*100}%)`, accentColor: '#EF4444' }} />
            </div>
          </div>

          <div>
            <div className="flex justify-between text-sm mb-4">
              <span className="text-dim">Venit extra lunar</span>
            </div>
            <div className="relative pt-1">
              {dragging === 'extra' && (
                <div className="absolute -top-5 text-xs font-bold text-success px-1.5 py-0.5 bg-emerald-50 rounded-md border border-emerald-200 -translate-x-1/2 pointer-events-none"
                  style={{ left: `calc(${(extraIncome/3000)*100}% + (8px - ${(extraIncome/3000)*100}*.16px))` }}>
                  {extraIncome} RON
                </div>
              )}
              <input type="range" min={0} max={3000} step={100} value={extraIncome}
                onChange={e => setExtraIncome(+e.target.value)}
                onMouseDown={() => setDragging('extra')} onMouseUp={() => setDragging(null)}
                onTouchStart={() => setDragging('extra')} onTouchEnd={() => setDragging(null)}
                className="w-full h-2 rounded-full appearance-none cursor-pointer accent-primary"
                style={{ background: `linear-gradient(to right, #10B981 ${(extraIncome/3000)*100}%, #E2E8F0 ${(extraIncome/3000)*100}%)` }} />
            </div>
          </div>
        </div>

        <button onClick={run} disabled={loading}
          className="w-full py-3 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-all disabled:opacity-50 flex items-center justify-center gap-2">
          {loading ? (
            <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
          ) : (
            <><TrendingUp size={18} /> Rulează simularea</>
          )}
        </button>
      </div>

      {/* Results */}
      {result && (
        <>
          <div className="h-12" />
          {/* Summary Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="glass-card animate-fade-up" style={{ animationDelay: '200ms' }}>
              <div className="w-10 h-10 rounded-xl bg-success/10 flex items-center justify-center mb-3">
                <TrendingUp size={20} className="text-success" />
              </div>
              <p className="text-2xl font-bold text-slate-800">{result.total_projected_savings.toLocaleString('ro-RO')} RON</p>
              <p className="text-sm text-dim mt-1">Economii totale proiectate</p>
              {compared && (
                <p className="text-xs text-success mt-2">
                  +{(result.total_projected_savings - compared.total_projected_savings).toFixed(0)} RON față de scenariul actual
                </p>
              )}
            </div>

            <div className="glass-card animate-fade-up" style={{ animationDelay: '300ms' }}>
              <div className="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center mb-3">
                <Target size={20} className="text-primary" />
              </div>
              <p className="text-2xl font-bold text-slate-800">
                {result.goal_reached_month ? `Luna ${result.goal_reached_month}` : '—'}
              </p>
              <p className="text-sm text-dim mt-1">Obiectiv economii atins</p>
              {!result.goal_reached_month && (
                <p className="text-xs text-warning mt-2">Obiectivul nu va fi atins în perioada simulată</p>
              )}
            </div>

            <div className="glass-card animate-fade-up" style={{ animationDelay: '400ms' }}>
              <div className="w-10 h-10 rounded-xl bg-blue-500/10 flex items-center justify-center mb-3">
                <TrendingDown size={20} className="text-blue-400" />
              </div>
              <p className="text-2xl font-bold text-slate-800">{result.monthly_avg.toLocaleString('ro-RO')} RON</p>
              <p className="text-sm text-dim mt-1">Cheltuieli medii lunare</p>
            </div>
          </div>

          <div className="h-12" />
          {/* Chart */}
          <div className="glass-card animate-fade-up" style={{ animationDelay: '500ms' }}>
            <h3 className="text-sm font-semibold text-slate-700 mb-4">Proiecție economii cumulate</h3>
            <ResponsiveContainer width="100%" height={320}>
              <AreaChart data={chartData}>
                <defs>
                  <linearGradient id="savingsGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#10B981" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#10B981" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="baselineGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#6C7080" stopOpacity={0.1} />
                    <stop offset="95%" stopColor="#6C7080" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#F1F5F9" />
                <XAxis dataKey="name" tick={{ fill: '#94A3B8', fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fill: '#94A3B8', fontSize: 11 }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={{ background: '#FFFFFF', border: '1px solid #E2E8F0', borderRadius: 12, color: '#0F172A', boxShadow: '0 4px 12px rgba(0,0,0,0.1)' }} />
                <ReferenceLine y={result.savings_goal} stroke="#FF6B00" strokeDasharray="5 5" label={{ value: 'Obiectiv', fill: '#FF6B00', fontSize: 11 }} />
                {compared && (
                  <Area type="monotone" dataKey="baseline" stroke="#6C7080" strokeWidth={1} strokeDasharray="4 4"
                    fill="url(#baselineGrad)" name="Fără schimbări" dot={false} />
                )}
                <Area type="monotone" dataKey="savings" stroke="#10B981" strokeWidth={2}
                  fill="url(#savingsGrad)" name="Cu optimizare"
                  dot={{ fill: '#10B981', strokeWidth: 0, r: 3 }} />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          <div className="h-12" />
          {/* Summary text */}
          <div className="glass-card animate-fade-up border-orange-200 bg-orange-50" style={{ animationDelay: '600ms' }}>
            <p className="text-slate-800 font-medium">📊 {result.summary}</p>
          </div>
        </>
      )}
    </div>
  )
}
