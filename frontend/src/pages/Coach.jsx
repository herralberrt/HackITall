import { useState, useRef, useEffect } from 'react'
import { useAuth } from '../context/AuthContext'
import api from '../services/api'
import { Send, Sparkles, Bot } from 'lucide-react'

const SUGGESTIONS = [
  { icon: '💰', text: 'Cum arată bugetul meu?' },
  { icon: '🎧', text: 'Vreau să cumpăr niște căști' },
  { icon: '📊', text: 'Ce categorii costă cel mai mult?' },
  { icon: '💡', text: 'Cum pot economisi mai mult?' },
  { icon: '🍕', text: 'Cheltuiesc prea mult pe mâncare?' },
  { icon: '🛒', text: 'Merită reducerile de sezon?' },
]

export default function Coach() {
  const { user } = useAuth()
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef(null)
  const inputRef = useRef(null)
  const textareaRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
      textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 160) + 'px'
    }
  }, [input])

  const send = async (text) => {
    const msg = text || input.trim()
    if (!msg || loading) return

    const updatedMessages = [...messages, { role: 'user', text: msg }]
    setMessages(updatedMessages)
    setInput('')
    setLoading(true)

    try {
      const history = updatedMessages
        .slice(-10)
        .map(m => ({ role: m.role, text: m.text }))

      const { data } = await api.post('/coach/', {
        message: msg,
        history: history.slice(0, -1),
      })
      setMessages(prev => [...prev, { role: 'ai', text: data.reply }])
    } catch (err) {
      setMessages(prev => [...prev, {
        role: 'ai',
        text: 'Scuze, am întâmpinat o eroare. Încearcă din nou.'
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

  const firstName = user?.full_name?.split(' ')[0] || 'Alex'
  const hasMessages = messages.length > 0

  return (
    <div className="flex flex-col h-[calc(100vh-5rem)] max-w-3xl mx-auto" style={{ marginLeft: 'calc(50% - min(50%, 24rem) - 32px)', marginRight: 'auto' }}>


      {/* Empty state — Claude-style centered greeting */}
      {!hasMessages && (
        <div className="flex-1 flex flex-col items-center justify-center animate-fade-up">
          <div className="w-14 h-14 rounded-2xl flex items-center justify-center mb-6"
            style={{ background: 'var(--primary)', color: 'var(--primary-foreground)', boxShadow: '0 4px 20px rgba(180,83,9,0.25)' }}>
            <Sparkles size={28} />
          </div>
          <h1 className="text-3xl font-bold mb-2" style={{ color: 'var(--foreground)' }}>
            Bună, {firstName}
          </h1>
          <p className="text-base mb-10" style={{ color: 'var(--muted-foreground)' }}>
            Cu ce te pot ajuta azi?
          </p>

          {/* Input — centered like Claude */}
          <div className="w-full max-w-2xl mb-6">
            <div className="rounded-2xl px-5 py-4 transition-all"
              style={{
                background: 'var(--card)',
                border: '1px solid var(--border)',
                boxShadow: '0 2px 12px rgba(0,0,0,0.06)',
              }}
            >
              <textarea
                ref={textareaRef}
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={handleKey}
                placeholder="Întreabă orice despre finanțele tale..."
                rows={1}
                className="w-full bg-transparent text-sm resize-none focus:outline-none leading-relaxed"
                style={{ color: 'var(--foreground)', maxHeight: '160px' }}
              />
              <div className="flex items-center justify-end mt-3 pt-2" style={{ borderTop: '1px solid var(--border)' }}>
                <button
                  onClick={() => send()}
                  disabled={!input.trim() || loading}
                  className="p-2 rounded-lg transition-all disabled:opacity-20 disabled:cursor-not-allowed"
                  style={{ background: 'var(--primary)', color: 'var(--primary-foreground)' }}
                >
                  <Send size={16} />
                </button>
              </div>
            </div>
          </div>

          {/* Suggestion chips — Claude style */}
          <div className="flex flex-wrap justify-center gap-3 max-w-2xl">
            {SUGGESTIONS.map((s, i) => (
              <button key={i} onClick={() => send(s.text)}
                className="flex items-center gap-2 px-4 py-2.5 rounded-full text-sm font-medium transition-all"
                style={{
                  background: 'var(--card)',
                  border: '1px solid var(--border)',
                  color: 'var(--foreground)',
                }}
                onMouseEnter={e => {
                  e.currentTarget.style.borderColor = 'var(--primary)'
                  e.currentTarget.style.background = 'var(--accent)'
                }}
                onMouseLeave={e => {
                  e.currentTarget.style.borderColor = 'var(--border)'
                  e.currentTarget.style.background = 'var(--card)'
                }}
              >
                <span>{s.icon}</span>
                <span>{s.text}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Conversation mode */}
      {hasMessages && (
        <>
          {/* Messages */}
          <div className="flex-1 overflow-y-auto py-8 space-y-8">
            {messages.map((msg, i) => (
              <div key={i} className={`animate-fade-up ${msg.role === 'user' ? 'flex justify-end' : ''}`}>
                {msg.role === 'ai' ? (
                  <div className="flex gap-4 max-w-2xl">
                    <div className="w-8 h-8 rounded-full flex items-center justify-center shrink-0 mt-1"
                      style={{ background: 'var(--primary)', color: 'var(--primary-foreground)' }}>
                      <Sparkles size={14} />
                    </div>
                    <div className="flex-1 text-[15px] leading-7 whitespace-pre-wrap"
                      style={{ color: 'var(--foreground)', wordBreak: 'break-word' }}>
                      {msg.text}
                    </div>
                  </div>
                ) : (
                  <div className="max-w-xl text-[15px] leading-7 whitespace-pre-wrap rounded-2xl px-5 py-3.5"
                    style={{
                      background: 'var(--accent)',
                      color: 'var(--foreground)',
                      wordBreak: 'break-word',
                    }}>
                    {msg.text}
                  </div>
                )}
              </div>
            ))}

            {loading && (
              <div className="flex gap-4 max-w-2xl animate-fade-up">
                <div className="w-8 h-8 rounded-full flex items-center justify-center shrink-0"
                  style={{ background: 'var(--primary)', color: 'var(--primary-foreground)' }}>
                  <Sparkles size={14} />
                </div>
                <div className="flex items-center gap-1.5 pt-2">
                  <div className="w-2 h-2 rounded-full animate-bounce" style={{ background: 'var(--primary)', animationDelay: '0ms' }} />
                  <div className="w-2 h-2 rounded-full animate-bounce" style={{ background: 'var(--primary)', animationDelay: '150ms' }} />
                  <div className="w-2 h-2 rounded-full animate-bounce" style={{ background: 'var(--primary)', animationDelay: '300ms' }} />
                </div>
              </div>
            )}

            <div ref={bottomRef} />
          </div>

          {/* Sticky input at bottom */}
          <div className="py-4">
            <div className="max-w-2xl mx-auto">
              <div className="rounded-2xl px-5 py-3 flex items-end gap-3"
                style={{
                  background: 'var(--card)',
                  border: '1px solid var(--border)',
                  boxShadow: '0 -2px 12px rgba(0,0,0,0.04)',
                }}
              >
                <textarea
                  ref={el => { inputRef.current = el; if (!textareaRef.current) textareaRef.current = el }}
                  value={input}
                  onChange={e => setInput(e.target.value)}
                  onKeyDown={handleKey}
                  placeholder="Scrie un mesaj..."
                  rows={1}
                  className="flex-1 bg-transparent text-sm resize-none focus:outline-none leading-relaxed py-1"
                  style={{ color: 'var(--foreground)', maxHeight: '120px' }}
                />
                <button
                  onClick={() => send()}
                  disabled={!input.trim() || loading}
                  className="p-2 rounded-lg transition-all disabled:opacity-20 disabled:cursor-not-allowed shrink-0 mb-0.5"
                  style={{ background: 'var(--primary)', color: 'var(--primary-foreground)' }}
                >
                  <Send size={16} />
                </button>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
