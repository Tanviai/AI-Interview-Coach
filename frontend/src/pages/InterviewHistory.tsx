import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  Award,
  Clock,
  ArrowRight,
  Building,
  Sparkles,
  AlertCircle,
  Trash2,
  TrendingUp,
  Video,
  CheckSquare,
  Square
} from 'lucide-react'
import api from '../services/api'

interface HistoryItem {
  id: number
  role: string
  company: string
  created_at: string
  overall_score: number | null
  technical_score?: number | null
  communication_score?: number | null
  type: string
  status: string
  duration_minutes?: number
  has_recordings?: boolean
  avg_wpm?: number | null
  visual_presence_score?: number | null
}

interface CompareSessionItem {
  session_id: number
  role: string
  company: string
  type: string
  created_at: string
  overall_score: number
  technical_score: number
  communication_score: number
  avg_wpm: number
  total_filler_words: number
  visual_presence_score: number
}

export default function InterviewHistory() {
  const navigate = useNavigate()
  const [history, setHistory] = useState<HistoryItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedIds, setSelectedIds] = useState<number[]>([])
  const [compareData, setCompareData] = useState<{
    sessions_compared: number
    overall_score_delta: number
    sessions: CompareSessionItem[]
  } | null>(null)
  const [comparing, setComparing] = useState(false)
  const [deletingId, setDeletingId] = useState<number | null>(null)

  const fetchHistory = async () => {
    try {
      const response = await api.get('/interview/history')
      setHistory(response.data)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load interview history.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchHistory()
  }, [])

  const toggleSelect = (id: number, e: React.MouseEvent) => {
    e.stopPropagation()
    setSelectedIds(prev => (prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]))
  }

  const handleCompare = async () => {
    setComparing(true)
    setError(null)
    try {
      const query = selectedIds.length >= 2 ? `?session_ids=${selectedIds.join(',')}` : ''
      const response = await api.get(`/interview/history/compare${query}`)
      setCompareData(response.data)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not compare selected sessions.')
    } finally {
      setComparing(false)
    }
  }

  const handleDeleteSession = async (sessionId: number, e: React.MouseEvent) => {
    e.stopPropagation()
    if (
      !window.confirm(
        'Permanently delete this interview session, analytics, and all stored video/audio recordings?'
      )
    ) {
      return
    }
    setDeletingId(sessionId)
    try {
      await api.delete(`/interview/session/${sessionId}`)
      setHistory(prev => prev.filter(item => item.id !== sessionId))
      setSelectedIds(prev => prev.filter(id => id !== sessionId))
      if (compareData) {
        setCompareData(prev =>
          prev
            ? {
                ...prev,
                sessions: prev.sessions.filter(s => s.session_id !== sessionId)
              }
            : null
        )
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to delete session.')
    } finally {
      setDeletingId(null)
    }
  }

  const getScoreBadge = (score: number | null) => {
    if (score === null) return 'bg-muted text-muted-foreground'
    if (score >= 80) return 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20'
    if (score >= 60) return 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20'
    return 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/20'
  }

  if (loading) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center">
        <div className="flex flex-col items-center space-y-4">
          <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin"></div>
          <p className="text-sm font-medium text-muted-foreground">Loading past interview records...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-5xl mx-auto space-y-8 py-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-border pb-6">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight text-foreground">Interview History</h1>
          <p className="text-muted-foreground text-sm mt-1">
            Review past evaluation reports, compare progress across sessions, or manage recording privacy.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          {history.length >= 2 && (
            <button
              type="button"
              onClick={handleCompare}
              disabled={comparing}
              className="inline-flex items-center gap-2 px-4 py-2.5 border border-border bg-card hover:bg-muted text-foreground font-semibold rounded-lg text-xs transition"
            >
              <TrendingUp size={15} className="text-primary" />
              <span>
                {selectedIds.length >= 2
                  ? `Compare Selected (${selectedIds.length})`
                  : 'Compare All Sessions'}
              </span>
            </button>
          )}
          <Link
            to="/interview"
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-primary text-primary-foreground font-semibold rounded-lg text-sm hover:bg-opacity-90 transition shadow-lg shadow-primary/20"
          >
            <Sparkles size={16} />
            <span>New Interview</span>
          </Link>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-destructive/10 border border-destructive/20 text-destructive text-sm rounded-lg flex items-center gap-3">
          <AlertCircle size={18} />
          <span>{error}</span>
        </div>
      )}

      {/* Session Comparison Trajectory Panel */}
      {compareData && compareData.sessions.length > 0 && (
        <div className="p-6 bg-card border border-border rounded-2xl shadow-sm space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-border pb-3">
            <div>
              <h2 className="font-bold text-base text-foreground flex items-center gap-2">
                <TrendingUp size={18} className="text-primary" />
                <span>Cross-Session Performance Comparison</span>
              </h2>
              <p className="text-xs text-muted-foreground">
                Comparing {compareData.sessions.length} completed interviews chronologically
              </p>
            </div>
            <div className="flex items-center gap-3">
              <span
                className={`px-3 py-1 rounded-full text-xs font-extrabold border ${
                  compareData.overall_score_delta >= 0
                    ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20'
                    : 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/20'
                }`}
              >
                Progression: {compareData.overall_score_delta >= 0 ? '+' : ''}
                {compareData.overall_score_delta}%
              </span>
              <button
                type="button"
                onClick={() => setCompareData(null)}
                className="text-xs text-muted-foreground hover:text-foreground font-medium"
              >
                Close
              </button>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-border text-muted-foreground uppercase text-[10px]">
                  <th className="py-2 pr-3">Session</th>
                  <th className="py-2 px-3">Date</th>
                  <th className="py-2 px-3">Overall</th>
                  <th className="py-2 px-3">Technical</th>
                  <th className="py-2 px-3">Comm.</th>
                  <th className="py-2 px-3">Pace (WPM)</th>
                  <th className="py-2 px-3">Fillers</th>
                  <th className="py-2 pl-3">Framing</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/60">
                {compareData.sessions.map(s => (
                  <tr key={s.session_id} className="text-foreground">
                    <td className="py-2.5 pr-3 font-semibold">
                      <Link to={`/interview/report/${s.session_id}`} className="hover:text-primary transition">
                        {s.role} ({s.company})
                      </Link>
                    </td>
                    <td className="py-2.5 px-3 text-muted-foreground">
                      {new Date(s.created_at).toLocaleDateString()}
                    </td>
                    <td className="py-2.5 px-3 font-extrabold text-primary">{s.overall_score}%</td>
                    <td className="py-2.5 px-3 font-semibold">{s.technical_score}%</td>
                    <td className="py-2.5 px-3 font-semibold">{s.communication_score}%</td>
                    <td className="py-2.5 px-3">{s.avg_wpm ? `${s.avg_wpm} WPM` : '—'}</td>
                    <td className="py-2.5 px-3">{s.total_filler_words}</td>
                    <td className="py-2.5 pl-3">
                      {s.visual_presence_score ? `${s.visual_presence_score}%` : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {history.length === 0 ? (
        <div className="p-10 bg-card rounded-2xl border border-border text-center space-y-4 max-w-md mx-auto">
          <div className="mx-auto w-12 h-12 rounded-xl bg-primary/10 text-primary flex items-center justify-center">
            <Award size={24} />
          </div>
          <h3 className="text-lg font-bold text-foreground">No Completed Interviews Yet</h3>
          <p className="text-xs text-muted-foreground leading-relaxed">
            Take your first mock interview to generate AI evaluation reports, video/speech analytics, and performance comparisons.
          </p>
          <Link
            to="/interview"
            className="inline-flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground text-xs font-bold rounded-lg hover:bg-opacity-95 transition"
          >
            <span>Start Practice Session</span>
            <ArrowRight size={14} />
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {history.map(item => {
            const isSelected = selectedIds.includes(item.id)
            const formattedDate = new Date(item.created_at).toLocaleDateString('en-US', {
              month: 'short',
              day: 'numeric',
              year: 'numeric'
            })
            return (
              <div
                key={item.id}
                onClick={() => navigate(`/interview/report/${item.id}`)}
                className={`p-5 bg-card border rounded-2xl cursor-pointer transition shadow-sm hover:shadow-md space-y-4 group ${
                  isSelected ? 'border-primary ring-2 ring-primary/20' : 'border-border hover:border-primary/50'
                }`}
              >
                <div className="flex justify-between items-start gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={e => toggleSelect(item.id, e)}
                        className="text-muted-foreground hover:text-primary transition"
                        title="Select session to compare"
                      >
                        {isSelected ? (
                          <CheckSquare size={15} className="text-primary" />
                        ) : (
                          <Square size={15} />
                        )}
                      </button>
                      <span className="text-[10px] font-bold text-primary uppercase tracking-wider block">
                        {item.type} Interview
                      </span>
                      {item.has_recordings && (
                        <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-muted text-muted-foreground text-[10px] font-medium">
                          <Video size={10} /> Media Stored
                        </span>
                      )}
                    </div>
                    <h3 className="font-bold text-base text-foreground mt-1 group-hover:text-primary transition truncate">
                      {item.role}
                    </h3>
                    <div className="flex items-center gap-2 text-xs text-muted-foreground mt-1">
                      <Building size={14} />
                      <span>{item.company}</span>
                    </div>
                  </div>
                  <div className={`px-3 py-1 rounded-lg text-sm font-extrabold flex-shrink-0 ${getScoreBadge(item.overall_score)}`}>
                    {item.overall_score !== null ? `${item.overall_score.toFixed(0)}%` : 'N/A'}
                  </div>
                </div>

                {/* Mini summary pills */}
                {(item.avg_wpm || item.visual_presence_score) && (
                  <div className="flex flex-wrap gap-2 text-[11px] text-muted-foreground">
                    {item.avg_wpm ? (
                      <span className="px-2 py-0.5 rounded bg-muted/60 border border-border">
                        Pace: {item.avg_wpm} WPM
                      </span>
                    ) : null}
                    {item.visual_presence_score ? (
                      <span className="px-2 py-0.5 rounded bg-muted/60 border border-border">
                        Framing: {item.visual_presence_score}%
                      </span>
                    ) : null}
                  </div>
                )}

                <div className="flex items-center justify-between border-t border-border pt-3 text-xs text-muted-foreground">
                  <span className="flex items-center gap-1.5">
                    <Clock size={14} />
                    <span>{formattedDate}</span>
                  </span>

                  <div className="flex items-center gap-3">
                    <button
                      type="button"
                      disabled={deletingId === item.id}
                      onClick={e => handleDeleteSession(item.id, e)}
                      className="inline-flex items-center gap-1 text-rose-600 dark:text-rose-400 hover:underline font-medium disabled:opacity-50"
                      title="Delete session and stored recordings"
                    >
                      <Trash2 size={13} />
                      <span>{deletingId === item.id ? 'Deleting...' : 'Delete'}</span>
                    </button>
                    <span className="text-primary font-semibold flex items-center gap-1 group-hover:translate-x-0.5 transition">
                      <span>Report</span>
                      <ArrowRight size={14} />
                    </span>
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
