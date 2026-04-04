import { useState, useRef, useEffect } from 'react'
import api from '../services/api'
import { Send, Bot, User, Sparkles, Lightbulb } from 'lucide-react'

const SUGGESTIONS = [
  'Cum arată bugetul meu luna asta?',
  'Vreau să-mi cumpăr niște căști. Mă sfătuiești?',
  'Ce categorii mă costă cel mai mult?',
  'Cum pot economisi mai mult?',
  'Am cheltuit prea mult pe mâncare?',
  'Merită să profit de reducerile Black Friday?',
]

export default function Coach() {
  const [messages, setMessages] = useState([
    {
      role: 'ai',
      text: 'Salut! 👋 Sunt Paylo Coach, asistentul tău financiar personal. Pot să te ajut cu:\n\n• Analiza cheltuielilor tale\n• Sugestii de economisire\n• Evaluarea unei achiziții (cu context economic actual)\n• Sfaturi personalizate bazate pe datele tale reale\n\nÎntreabă-mă orice — de la "Pot să-mi permit niște căști?" la "Cum mă afectează inflația?"',
    },
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const send = async (text) => {
    const msg = text || input.trim()
    if (!msg || loading) return

    const updatedMessages = [...messages, { role: 'user', text: msg }]
    setMessages(updatedMessages)
    setInput('')
    setLoading(true)

    try {
      // Send conversation history (exclude the initial greeting) for multi-turn context
      const history = updatedMessages
        .slice(1)  // skip AI greeting
        .slice(-10) // keep last 10 messages
        .map(m => ({ role: m.role, text: m.text }))

      const { data } = await api.post('/coach/', {
        message: msg,
        history: history.slice(0, -1), // exclude the current message from history
      })
      setMessages(prev => [...prev, { role: 'ai', text: data.reply }])
    } catch (err) {
      setMessages(prev => [...prev, {
        role: 'ai',
        text: 'Scuze, am întâmpinat o eroare. Încearcă din nou. 🙁'
      }])
    } finally {
      setLoading(false)
      inputRef.current?.focus()
    }
  }

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      send()
    }
  }

  return (
    <div className="flex flex-col h-[calc(100vh-4rem)] lg:h-[calc(100vh-4rem)]">
      {/* Header */}
      <div className="animate-fade-up mb-4">
        <h1 className="text-2xl font-bold text-slate-800 flex items-center gap-2">
          <Bot size={28} className="text-primary" /> AI Coach
        </h1>
        <p className="text-dim mt-1">Asistentul tău financiar personal — bazat pe datele tale reale + context economic actual</p>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto space-y-4 pb-4 pr-2">
        {messages.map((msg, i) => (
          <div key={i} className={`flex gap-3 animate-fade-up ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            {msg.role === 'ai' && (
              <div className="w-8 h-8 rounded-xl bg-primary/10 flex items-center justify-center shrink-0 mt-1">
                <Bot size={16} className="text-primary" />
              </div>
            )}
            <div className={`max-w-[80%] px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap ${
              msg.role === 'user' ? 'chat-bubble-user text-white' : 'chat-bubble-ai text-slate-800'
            }`}>
              {msg.text}
            </div>
            {msg.role === 'user' && (
              <div className="w-8 h-8 rounded-xl bg-slate-100 flex items-center justify-center shrink-0 mt-1">
                <User size={16} className="text-dim" />
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div className="flex gap-3">
            <div className="w-8 h-8 rounded-xl bg-primary/10 flex items-center justify-center shrink-0">
              <Bot size={16} className="text-primary" />
            </div>
            <div className="chat-bubble-ai px-4 py-3 flex items-center gap-1">
              <div className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
              <div className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
              <div className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Suggestions */}
      {messages.length <= 2 && (
        <div className="flex flex-wrap gap-2 mb-4">
          {SUGGESTIONS.map((s, i) => (
            <button key={i} onClick={() => send(s)}
              className="px-3 py-2 bg-white border border-slate-200 rounded-xl text-xs text-slate-600 hover:text-primary hover:border-orange-200 hover:bg-orange-50 transition-all flex items-center gap-1.5 shadow-sm">
              <Lightbulb size={12} className="text-primary" /> {s}
            </button>
          ))}
        </div>
      )}

      {/* Input */}
      <div className="glass-card !p-3">
        <div className="flex items-end gap-3">
          <textarea
            ref={inputRef}
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKey}
            placeholder="Întreabă orice despre finanțele tale..."
            rows={1}
            className="flex-1 bg-transparent text-slate-800 placeholder:text-slate-400 text-sm resize-none focus:outline-none py-2"
            style={{ maxHeight: '120px' }}
          />
          <button
            onClick={() => send()}
            disabled={!input.trim() || loading}
              className="p-2.5 bg-primary hover:bg-primary-hover text-white rounded-xl transition-all disabled:opacity-30 disabled:cursor-not-allowed shrink-0 shadow-md hover:shadow-lg"
          >
            <Send size={18} />
          </button>
        </div>
      </div>
    </div>
  )
}
