import { useState, useEffect, useRef } from 'react'
import { Sparkles, Send, Bot, User } from 'lucide-react'
import api from '../services/api'

interface Message {
  id?: number
  sender: 'user' | 'assistant'
  message: string
  created_at?: string
}

const TOPIC_SUGGESTIONS = [
  { label: "📄 Resume Tips", prompt: "How should I structure my resume bullet points for software engineering placements?" },
  { label: "🎯 Interview Strategy", prompt: "What are the best tips to ace technical mock interviews and communicate effectively?" },
  { label: "🚀 High-Impact Projects", prompt: "What are 3 unique full-stack or AI project ideas that impress recruiters?" },
  { label: "💼 Placement Roadmap", prompt: "Give me a step-by-step 3-month preparation plan for campus and off-campus placements." },
  { label: "🤝 Common HR Questions", prompt: "How should I answer 'Tell me about yourself' and 'What is your greatest weakness'?" },
  { label: "💰 Salary Negotiation", prompt: "How do I negotiate my first software engineering package or CTC professionally?" }
]

export default function CareerMentor() {
  const [messages, setMessages] = useState<Message[]>([])
  const [inputText, setInputText] = useState('')
  const [sending, setSending] = useState(false)
  const [loading, setLoading] = useState(true)

  const chatEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const fetchHistory = async () => {
      try {
        const response = await api.get('/mentor/history')
        if (response.data.length > 0) {
          setMessages(response.data)
        } else {
          // Welcome greeting
          setMessages([
            {
              sender: 'assistant',
              message: "👋 Hi there! I'm your **AI Career Mentor**.\n\nI can help you prepare for technical interviews, improve your resume, brainstorm portfolio projects, and navigate placement salary discussions. What would you like to work on today?"
            }
          ])
        }
      } catch (err) {
        console.error("Failed to load mentor history:", err)
      } finally {
        setLoading(false)
      }
    }
    fetchHistory()
  }, [])

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = async (messageToSend?: string) => {
    const text = messageToSend || inputText
    if (!text.trim() || sending) return

    const userMsg: Message = { sender: 'user', message: text }
    setMessages(prev => [...prev, userMsg])
    setInputText('')
    setSending(true)

    try {
      const response = await api.post('/mentor/chat', { message: text })
      const botMsg: Message = {
        sender: 'assistant',
        message: response.data.reply
      }
      setMessages(prev => [...prev, botMsg])
    } catch (err: any) {
      setMessages(prev => [
        ...prev,
        {
          sender: 'assistant',
          message: "⚠️ Sorry, I encountered an issue retrieving mentorship advice. Please try again."
        }
      ])
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6 py-4 flex flex-col h-[calc(100vh-8rem)]">
      {/* Header */}
      <div className="border-b border-border pb-3 flex-shrink-0">
        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight flex items-center gap-2.5">
          <Sparkles className="text-primary" size={26} />
          <span>AI Career Mentor</span>
        </h1>
        <p className="text-xs text-muted-foreground mt-0.5">
          Ask questions on placements, resume building, compensation, and interview strategies.
        </p>
      </div>

      {/* Quick Topic Pills */}
      <div className="flex items-center gap-2 overflow-x-auto pb-1 flex-shrink-0 scrollbar-none">
        {TOPIC_SUGGESTIONS.map((topic, idx) => (
          <button
            key={idx}
            type="button"
            onClick={() => handleSend(topic.prompt)}
            disabled={sending}
            className="px-3 py-1.5 bg-card hover:bg-primary/10 hover:border-primary/40 border border-border rounded-full text-xs font-semibold text-muted-foreground hover:text-primary transition whitespace-nowrap flex-shrink-0 shadow-xs disabled:opacity-50"
          >
            {topic.label}
          </button>
        ))}
      </div>

      {/* Messages Scroll Feed */}
      <div className="flex-1 bg-card border border-border rounded-2xl p-4 sm:p-6 overflow-y-auto space-y-4 shadow-sm scrollbar-thin">
        {loading ? (
          <div className="h-full flex items-center justify-center">
            <div className="w-8 h-8 border-3 border-primary border-t-transparent rounded-full animate-spin"></div>
          </div>
        ) : (
          messages.map((m, idx) => (
            <div
              key={idx}
              className={`flex items-start gap-3 max-w-[88%] ${
                m.sender === 'user' ? 'ml-auto justify-end' : ''
              }`}
            >
              {m.sender === 'assistant' && (
                <div className="w-8 h-8 rounded-lg bg-primary/20 text-primary flex items-center justify-center flex-shrink-0 mt-0.5">
                  <Bot size={18} />
                </div>
              )}

              <div
                className={`p-4 rounded-2xl text-xs sm:text-sm leading-relaxed whitespace-pre-wrap ${
                  m.sender === 'user'
                    ? 'bg-primary text-primary-foreground font-medium rounded-tr-xs'
                    : 'bg-muted/30 border border-border/80 text-foreground rounded-tl-xs'
                }`}
              >
                {m.message}
              </div>

              {m.sender === 'user' && (
                <div className="w-8 h-8 rounded-lg bg-primary text-primary-foreground flex items-center justify-center flex-shrink-0 mt-0.5 font-bold text-xs">
                  <User size={16} />
                </div>
              )}
            </div>
          ))
        )}

        {sending && (
          <div className="flex items-center gap-3 max-w-[85%] animate-pulse">
            <div className="w-8 h-8 rounded-lg bg-primary/20 text-primary flex items-center justify-center flex-shrink-0">
              <Bot size={18} />
            </div>
            <div className="p-3 bg-muted/30 border border-border rounded-xl text-xs text-muted-foreground">
              Career mentor is thinking...
            </div>
          </div>
        )}

        <div ref={chatEndRef} />
      </div>

      {/* Input Form Bar */}
      <form
        onSubmit={(e) => {
          e.preventDefault()
          handleSend()
        }}
        className="flex items-center gap-2 flex-shrink-0"
      >
        <div className="relative flex-1">
          <input
            type="text"
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            disabled={sending}
            placeholder="Ask your career mentor anything about interviews, salary, or resume..."
            className="w-full p-3.5 pl-4 pr-10 bg-card border border-border rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-primary placeholder-muted-foreground/60 transition shadow-sm"
          />
        </div>
        <button
          type="submit"
          disabled={sending || !inputText.trim()}
          className="p-3.5 bg-primary text-primary-foreground font-bold rounded-xl hover:bg-opacity-95 transition shadow-sm disabled:opacity-50 flex-shrink-0"
        >
          <Send size={18} />
        </button>
      </form>
    </div>
  )
}
