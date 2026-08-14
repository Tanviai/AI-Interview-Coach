import React from 'react'
import { CheckCircle2, AlertCircle, FileText, HelpCircle } from 'lucide-react'
import { ATSAnalysisResult } from '../../hooks/useResume'

interface ATSScoreProps {
  analysis: ATSAnalysisResult
}

export default function ATSScore({ analysis }: ATSScoreProps) {
  const score = analysis.ats_score

  // Determine color theme based on score range
  const getScoreColor = (val: number) => {
    if (val >= 80) return { text: 'text-emerald-500', border: 'border-emerald-500/20', bg: 'bg-emerald-500/5', stroke: '#10b981' }
    if (val >= 50) return { text: 'text-amber-500', border: 'border-amber-500/20', bg: 'bg-amber-500/5', stroke: '#f59e0b' }
    return { text: 'text-rose-500', border: 'border-rose-500/20', bg: 'bg-rose-500/5', stroke: '#f43f5e' }
  }

  const colors = getScoreColor(score)

  // Circular progress math
  const radius = 50
  const circumference = 2 * Math.PI * radius
  const strokeDashoffset = circumference - (score / 100) * circumference

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Visual score circle */}
      <div className={`p-6 rounded-xl border ${colors.border} ${colors.bg} flex flex-col items-center justify-center text-center space-y-4`}>
        <h3 className="font-bold text-lg">ATS Performance Score</h3>
        
        <div className="relative w-36 h-36 flex items-center justify-center">
          <svg className="w-full h-full transform -rotate-90">
            <circle
              cx="72"
              cy="72"
              r={radius}
              className="stroke-muted-foreground/10"
              strokeWidth="10"
              fill="transparent"
            />
            <circle
              cx="72"
              cy="72"
              r={radius}
              stroke={colors.stroke}
              strokeWidth="10"
              fill="transparent"
              strokeDasharray={circumference}
              strokeDashoffset={strokeDashoffset}
              strokeLinecap="round"
              className="transition-all duration-1000 ease-out"
            />
          </svg>
          <div className="absolute flex flex-col items-center justify-center">
            <span className={`text-4xl font-extrabold tracking-tight ${colors.text}`}>{score}</span>
            <span className="text-xs text-muted-foreground font-semibold mt-0.5">out of 100</span>
          </div>
        </div>

        <p className="text-xs text-muted-foreground leading-normal max-w-[200px]">
          AI-powered feedback based on section completeness, keyword density, and structural parameters.
        </p>
      </div>

      {/* Analysis details lists */}
      <div className="lg:col-span-2 grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Strengths */}
        {analysis.strengths && analysis.strengths.length > 0 && (
          <div className="p-5 bg-card rounded-xl border border-border space-y-3">
            <h4 className="font-semibold text-sm flex items-center gap-2 text-emerald-500">
              <CheckCircle2 size={16} />
              <span>Strengths</span>
            </h4>
            <ul className="space-y-1.5 text-xs text-muted-foreground">
              {analysis.strengths.map((str, idx) => (
                <li key={idx} className="flex items-start gap-1.5">
                  <span className="text-emerald-500">•</span>
                  <span>{str}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Weaknesses */}
        {analysis.weaknesses && analysis.weaknesses.length > 0 && (
          <div className="p-5 bg-card rounded-xl border border-border space-y-3">
            <h4 className="font-semibold text-sm flex items-center gap-2 text-rose-500">
              <AlertCircle size={16} />
              <span>Areas for Improvement</span>
            </h4>
            <ul className="space-y-1.5 text-xs text-muted-foreground">
              {analysis.weaknesses.map((weak, idx) => (
                <li key={idx} className="flex items-start gap-1.5">
                  <span className="text-rose-500">•</span>
                  <span>{weak}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Formatting Suggestions */}
        {analysis.formatting_suggestions && analysis.formatting_suggestions.length > 0 && (
          <div className="p-5 bg-card rounded-xl border border-border space-y-3">
            <h4 className="font-semibold text-sm flex items-center gap-2 text-primary">
              <FileText size={16} />
              <span>Structure & Layout</span>
            </h4>
            <ul className="space-y-1.5 text-xs text-muted-foreground">
              {analysis.formatting_suggestions.map((fmt, idx) => (
                <li key={idx} className="flex items-start gap-1.5">
                  <span className="text-primary">•</span>
                  <span>{fmt}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Missing Sections */}
        {analysis.missing_sections && analysis.missing_sections.length > 0 && (
          <div className="p-5 bg-card rounded-xl border border-border space-y-3">
            <h4 className="font-semibold text-sm flex items-center gap-2 text-amber-500">
              <HelpCircle size={16} />
              <span>Missing Sections</span>
            </h4>
            <div className="flex flex-wrap gap-2 pt-1">
              {analysis.missing_sections.map((sect, idx) => (
                <span 
                  key={idx} 
                  className="px-2.5 py-1 bg-amber-500/10 text-amber-500 border border-amber-500/20 rounded-md text-[10px] font-bold uppercase tracking-wider"
                >
                  {sect}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
