import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Briefcase, CheckCircle2, AlertTriangle, Sparkles, ArrowRight } from 'lucide-react'
import { useMatchJobDescription } from '../../hooks/useResume'

export default function JobMatch() {
  const navigate = useNavigate()
  const [jobDescription, setJobDescription] = useState('')
  const matchMutation = useMatchJobDescription()

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!jobDescription.trim()) return
    matchMutation.mutate(jobDescription)
  }

  const result = matchMutation.data

  return (
    <div className="space-y-6">
      <div className="p-5 bg-card rounded-xl border border-border space-y-4">
        <h3 className="font-bold text-base flex items-center gap-2">
          <Briefcase size={18} className="text-primary" />
          <span>Job Description Matching</span>
        </h3>
        <p className="text-xs text-muted-foreground">
          Paste the job posting description below to compare it against your resume. We will calculate a match score and extract missing skills.
        </p>

        <form onSubmit={handleSubmit} className="space-y-4">
          <textarea
            value={jobDescription}
            onChange={(e) => setJobDescription(e.target.value)}
            rows={6}
            placeholder="Paste job description here..."
            className="w-full p-3 border border-border bg-input/40 placeholder-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent rounded-lg text-sm transition"
            required
          />
          <button
            type="submit"
            disabled={matchMutation.isPending || !jobDescription.trim()}
            className="px-5 py-2.5 bg-primary text-primary-foreground font-semibold rounded-lg text-sm hover:bg-opacity-90 transition shadow-lg shadow-primary/20 disabled:opacity-50"
          >
            {matchMutation.isPending ? 'Analyzing Match...' : 'Analyze Match'}
          </button>
        </form>
      </div>

      {result && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 animate-fade-in">
          {/* Match Score Gauge */}
          <div className="p-6 bg-card rounded-xl border border-border flex flex-col items-center justify-center text-center space-y-3">
            <h4 className="font-bold text-sm text-muted-foreground uppercase tracking-wider">Role Alignment</h4>
            
            <div className="relative w-28 h-28 flex items-center justify-center">
              <svg className="w-full h-full transform -rotate-90">
                <circle
                  cx="56"
                  cy="56"
                  r="40"
                  className="stroke-muted-foreground/10"
                  strokeWidth="8"
                  fill="transparent"
                />
                <circle
                  cx="56"
                  cy="56"
                  r="40"
                  stroke="#6366f1"
                  strokeWidth="8"
                  fill="transparent"
                  strokeDasharray={2 * Math.PI * 40}
                  strokeDashoffset={2 * Math.PI * 40 - (result.match_score / 100) * 2 * Math.PI * 40}
                  strokeLinecap="round"
                  className="transition-all duration-1000 ease-out"
                />
              </svg>
              <div className="absolute flex flex-col items-center">
                <span className="text-3xl font-extrabold text-primary">{result.match_score}%</span>
                <span className="text-[10px] text-muted-foreground font-bold">Match</span>
              </div>
            </div>

            <p className="text-xs text-muted-foreground leading-normal max-w-[220px]">
              {result.match_score >= 80 
                ? "Excellent match! Your profile is highly compatible with this job posting." 
                : result.match_score >= 50 
                ? "Moderate match. Consider adding missing keywords to align closer." 
                : "Low match. High amount of missing required skills."}
            </p>

            <button
              onClick={() => navigate('/interview', { state: { jobDescription } })}
              className="mt-2 w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 bg-primary text-primary-foreground font-bold rounded-lg text-xs hover:bg-opacity-95 transition shadow-md shadow-primary/10"
            >
              <Sparkles size={14} />
              <span>Start Tailored Interview</span>
              <ArrowRight size={14} />
            </button>
          </div>

          {/* Matched vs Missing Skills */}
          <div className="lg:col-span-2 grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Matched Skills */}
            <div className="p-5 bg-card rounded-xl border border-border space-y-3">
              <h4 className="font-semibold text-xs text-emerald-500 uppercase tracking-wider flex items-center gap-1.5">
                <CheckCircle2 size={14} />
                <span>Matched Skills ({result.matched_skills.length})</span>
              </h4>
              <div className="flex flex-wrap gap-1.5 pt-1">
                {result.matched_skills.map((skill, idx) => (
                  <span key={idx} className="px-2 py-0.5 bg-emerald-500/10 text-emerald-500 border border-emerald-500/20 rounded-md text-[11px] font-medium">
                    {skill}
                  </span>
                ))}
                {result.matched_skills.length === 0 && (
                  <span className="text-xs text-muted-foreground italic">No matching skills found.</span>
                )}
              </div>
            </div>

            {/* Missing Skills */}
            <div className="p-5 bg-card rounded-xl border border-border space-y-3">
              <h4 className="font-semibold text-xs text-rose-500 uppercase tracking-wider flex items-center gap-1.5">
                <AlertTriangle size={14} />
                <span>Missing Skills ({result.missing_skills.length})</span>
              </h4>
              <div className="flex flex-wrap gap-1.5 pt-1">
                {result.missing_skills.map((skill, idx) => (
                  <span key={idx} className="px-2 py-0.5 bg-rose-500/10 text-rose-500 border border-rose-500/20 rounded-md text-[11px] font-medium">
                    {skill}
                  </span>
                ))}
                {result.missing_skills.length === 0 && (
                  <span className="text-xs text-muted-foreground italic">No missing skills detected.</span>
                )}
              </div>
            </div>

            {/* Recommendations */}
            {result.recommendations && result.recommendations.length > 0 && (
              <div className="md:col-span-2 p-5 bg-card rounded-xl border border-border space-y-3">
                <h4 className="font-semibold text-sm">Resume Optimization Suggestions</h4>
                <ul className="space-y-1.5 text-xs text-muted-foreground">
                  {result.recommendations.map((rec, idx) => (
                    <li key={idx} className="flex items-start gap-1.5">
                      <span className="text-primary font-bold">•</span>
                      <span>{rec}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
