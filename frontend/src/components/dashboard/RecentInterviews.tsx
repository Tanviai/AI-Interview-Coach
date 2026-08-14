import { Link } from 'react-router-dom'
import { Calendar, ChevronRight } from 'lucide-react'
import type { RecentInterview } from '../../types/dashboard'

interface RecentInterviewsProps {
  interviews: RecentInterview[]
  loading?: boolean
}

function formatInterviewLabel(interview: RecentInterview) {
  const company = interview.company ? `${interview.company} ` : ''
  return `${company}${interview.type}`.trim()
}

function formatDate(value: string) {
  return new Date(value).toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  })
}

export default function RecentInterviews({ interviews, loading }: RecentInterviewsProps) {
  return (
    <div className="p-5 sm:p-6 bg-card rounded-xl border border-border shadow-sm">
      <h2 className="text-lg font-semibold mb-4">Recent Interviews</h2>

      {loading ? (
        <div className="space-y-3 animate-pulse">
          {Array.from({ length: 3 }).map((_, i) => (
            <div key={i} className="h-14 bg-muted/20 rounded-lg" />
          ))}
        </div>
      ) : interviews.length === 0 ? (
        <div className="text-center py-8 px-4">
          <p className="text-sm text-muted-foreground mb-4">
            No interviews yet. Start your first mock interview.
          </p>
          <Link
            to="/interview"
            className="inline-flex items-center justify-center px-4 py-2.5 bg-primary text-primary-foreground rounded-lg text-sm font-semibold hover:bg-opacity-90 transition"
          >
            Start Interview
          </Link>
        </div>
      ) : (
        <div className="space-y-2">
          {interviews.map((interview) => (
            <div
              key={interview.id}
              className="flex items-center justify-between gap-3 p-3 rounded-lg border border-border/60 hover:bg-muted/30 transition"
            >
              <div className="min-w-0 flex-1">
                <p className="text-sm font-semibold truncate">{formatInterviewLabel(interview)}</p>
                <div className="flex items-center gap-2 text-xs text-muted-foreground mt-0.5">
                  <Calendar size={12} className="flex-shrink-0" />
                  <span>{formatDate(interview.completed_at || interview.created_at)}</span>
                  <span className="capitalize">· {interview.status.replace('_', ' ')}</span>
                </div>
              </div>
              <div className="flex items-center gap-2 flex-shrink-0">
                {interview.score != null ? (
                  <span className="text-sm font-bold text-primary">{interview.score.toFixed(0)}%</span>
                ) : (
                  <span className="text-xs text-muted-foreground">—</span>
                )}
                <ChevronRight size={16} className="text-muted-foreground" />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
