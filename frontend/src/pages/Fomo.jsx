import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../services/api'
import { Flame, ChevronRight, ArrowRight, RotateCcw } from 'lucide-react'

const PROFILE_COLORS = {
  rational: { bg: 'bg-emerald-50', border: 'border-emerald-200', badge: 'bg-emerald-100 text-emerald-700', bar: '#10B981', progress: 'bg-emerald-400' },
  moderate: { bg: 'bg-amber-50',   border: 'border-amber-200',   badge: 'bg-amber-100 text-amber-700',   bar: '#F59E0B', progress: 'bg-amber-400'   },
  intense:  { bg: 'bg-red-50',     border: 'border-red-200',     badge: 'bg-red-100 text-red-700',     bar: '#EF4444', progress: 'bg-red-400'      },
}

export default function Fomo() {
  const navigate = useNavigate()
  const [questions, setQuestions] = useState([])
  const [answers, setAnswers] = useState({})
  const [current, setCurrent] = useState(0)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [existingProfile, setExistingProfile] = useState(null)

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    try {
      const [qRes, pRes] = await Promise.all([
        api.get('/fomo/questions'),
        api.get('/fomo/profile'),
      ])
      setQuestions(qRes.data.questions)
      if (pRes.data.completed) setExistingProfile(pRes.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  const selectAnswer = (questionId, value) => {
    setAnswers(prev => ({ ...prev, [questionId]: value }))
  }

  const next = () => {
    if (current < questions.length - 1) {
      setCurrent(c => c + 1)
    } else {
      submitQuiz()
    }
  }

  const submitQuiz = async () => {
    setSubmitting(true)
    try {
      const ansArr = questions.map(q => ({ question_id: q.id, value: answers[q.id] ?? 0 }))
      const { data } = await api.post('/fomo/quiz', { answers: ansArr })
      setResult(data)
    } catch (err) {
      console.error(err)
    } finally {
      setSubmitting(false)
    }
  }

  const resetQuiz = () => {
    setAnswers({})
    setCurrent(0)
    setResult(null)
    setExistingProfile(null)
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: 'linear-gradient(135deg, #FFF7F0 0%, #F0F4F8 60%, #EEF2FF 100%)' }}>
        <div className="w-10 h-10 border-3 border-primary border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  const displayProfile = result || existingProfile

  return (
    <div className="min-h-screen flex items-center justify-center p-4 py-8"
      style={{ background: 'linear-gradient(135deg, #FFF7F0 0%, #F0F4F8 60%, #EEF2FF 100%)' }}>
      <div className="w-full max-w-lg animate-fade-up">

        {/* Header */}
        <div className="text-center mb-8">
          <div className="w-14 h-14 rounded-2xl bg-primary mx-auto flex items-center justify-center mb-3 pulse-glow shadow-lg">
            <Flame size={26} className="text-white" />
          </div>
          <h1 className="text-3xl font-bold">
            <span className="text-primary">Pay</span><span className="text-slate-800">lo</span>
          </h1>
          <p className="text-dim mt-1 text-sm">Analiza FOMO — Profilul tău de cumpărător</p>
        </div>

        {/* Result / Existing Profile */}
        {displayProfile && (
          <>
            {(() => {
              const c = PROFILE_COLORS[displayProfile.fomo_type] || PROFILE_COLORS.moderate
              const pct = Math.round((displayProfile.fomo_score / 10) * 100)
              return (
                <div className={`glass-card ${c.bg} ${c.border} space-y-5`}>
                  {/* Score */}
                  <div className="flex items-center gap-4">
                    <div className="text-5xl">{displayProfile.emoji}</div>
                    <div>
                      <p className="text-xl font-bold text-slate-800">{displayProfile.label}</p>
                      <span className={`text-xs font-semibold px-2.5 py-1 rounded-full ${c.badge}`}>
                        Scor FOMO: {displayProfile.fomo_score} / 10
                      </span>
                    </div>
                  </div>

                  {/* Progress bar */}
                  <div>
                    <div className="h-3 bg-slate-200 rounded-full overflow-hidden">
                      <div className="h-full rounded-full transition-all duration-1000"
                        style={{ width: `${pct}%`, background: c.bar }} />
                    </div>
                    <div className="flex justify-between text-xs text-dim mt-1">
                      <span>Rațional (0)</span>
                      <span>Intens (10)</span>
                    </div>
                  </div>

                  {/* Description */}
                  <p className="text-sm text-slate-700 leading-relaxed">{displayProfile.description}</p>

                  {/* Tip */}
                  <div className="bg-white rounded-xl px-4 py-3 border border-slate-200">
                    <p className="text-xs font-semibold text-primary mb-1">💡 Sfatul Paylo</p>
                    <p className="text-sm text-slate-700">{displayProfile.tip}</p>
                  </div>

                  {/* Actions */}
                  <div className="flex gap-3">
                    <button onClick={resetQuiz}
                      className="flex-1 py-2.5 bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold rounded-xl transition-all flex items-center justify-center gap-2 text-sm">
                      <RotateCcw size={15} /> Refă quiz-ul
                    </button>
                    <button onClick={() => navigate('/')}
                      className="flex-1 py-2.5 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-all shadow-md hover:shadow-lg flex items-center justify-center gap-2 text-sm">
                      Dashboard <ArrowRight size={15} />
                    </button>
                  </div>
                </div>
              )
            })()}
          </>
        )}

        {/* Quiz */}
        {!displayProfile && questions.length > 0 && (
          <div className="glass-card space-y-6">
            {/* Progress */}
            <div>
              <div className="flex justify-between text-xs text-dim mb-2">
                <span className="font-semibold text-slate-700">Întrebarea {current + 1} din {questions.length}</span>
                <span>{Math.round(((current + 1) / questions.length) * 100)}% completat</span>
              </div>
              <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                <div className="h-full bg-primary rounded-full transition-all duration-500"
                  style={{ width: `${((current + 1) / questions.length) * 100}%` }} />
              </div>
            </div>

            {/* Question */}
            <div className="animate-fade-up">
              <p className="text-lg font-bold text-slate-800 leading-snug">
                {questions[current].text}
              </p>
            </div>

            {/* Options */}
            <div className="space-y-3">
              {questions[current].options.map(opt => (
                <button key={opt.value} type="button"
                  onClick={() => selectAnswer(questions[current].id, opt.value)}
                  className={`w-full px-4 py-4 rounded-xl text-left text-sm font-medium transition-all border ${
                    answers[questions[current].id] === opt.value
                      ? 'bg-orange-50 border-primary text-primary shadow-sm'
                      : 'bg-slate-50 border-slate-200 text-slate-700 hover:border-orange-200 hover:bg-orange-50/50'
                  }`}>
                  <div className="flex items-center gap-3">
                    <div className={`w-5 h-5 rounded-full border-2 flex items-center justify-center shrink-0 transition-all ${
                      answers[questions[current].id] === opt.value
                        ? 'border-primary bg-primary'
                        : 'border-slate-300'
                    }`}>
                      {answers[questions[current].id] === opt.value && (
                        <div className="w-2 h-2 bg-white rounded-full" />
                      )}
                    </div>
                    {opt.label}
                  </div>
                </button>
              ))}
            </div>

            {/* Navigation */}
            <div className="flex gap-3">
              {current > 0 && (
                <button onClick={() => setCurrent(c => c - 1)}
                  className="px-5 py-3 bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold rounded-xl transition-all text-sm">
                  ← Înapoi
                </button>
              )}
              <button
                onClick={next}
                disabled={answers[questions[current].id] === undefined || submitting}
                className="flex-1 py-3 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-all shadow-md hover:shadow-lg disabled:opacity-40 flex items-center justify-center gap-2 text-sm">
                {submitting ? (
                  <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                ) : (
                  <>
                    {current === questions.length - 1 ? 'Vezi rezultatul 🎯' : 'Continuă'}
                    {current < questions.length - 1 && <ChevronRight size={16} />}
                  </>
                )}
              </button>
            </div>

            {/* Skip to dashboard */}
            <p className="text-center text-xs text-dim">
              <button onClick={() => navigate('/')} className="hover:text-primary transition-colors">
                Sari peste → Completează mai târziu
              </button>
            </p>
          </div>
        )}
      </div>
    </div>
  )
}
