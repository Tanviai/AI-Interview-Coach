import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Award,
  CheckCircle2,
  AlertCircle,
  Sparkles,
  FileText,
  ChevronDown,
  ChevronUp,
  Download,
  LayoutDashboard,
  Target,
  BookOpen,
  Mic,
  Eye,
  Shield,
  Trash2,
  Clock,
  Activity,
  BarChart3
} from 'lucide-react'

export interface QuestionReportItem {
  id: number
  question_number: number
  question_text: string
  user_answer: string
  video_url?: string | null
  audio_url?: string | null
  score: number
  feedback_text: string
  evaluation_json?: any
  video_analytics?: any
  audio_analytics?: any
  grounding_mode?: string | null
  retrieved_sources?: any[] | null
  star_analysis?: {
    star_score: number
    situation_present: boolean
    task_present: boolean
    action_present: boolean
    result_present: boolean
    missing_sections: string[]
    improved_version: string
  }
}

export interface FullReportData {
  session_id: number
  role: string
  company: string
  interview_type: string
  difficulty: string
  experience_level?: string
  duration_minutes?: number
  created_at?: string
  completed_at?: string
  overall_score: number
  star_score?: number
  communication_score: number
  technical_score: number
  confidence_score: number
  relevance_score?: number
  completeness_score?: number
  category_averages?: Record<string, number>
  speaking_metrics?: {
    analyzed_responses?: number
    avg_words_per_minute?: number
    pacing_assessment?: string
    total_speaking_duration_sec?: number
    total_filler_words?: number
    avg_filler_rate_pct?: number
    filler_breakdown?: Record<string, number>
    total_long_pauses?: number
    longest_pause_sec?: number
    total_speech_interruptions?: number
    speaking_consistency_score?: number
    suggestions?: string[]
  }
  visual_metrics?: {
    analyzed_videos?: number
    avg_visual_presence_score?: number
    avg_face_visibility_pct?: number
    avg_camera_alignment_pct?: number
    avg_camera_gaze_pct?: number
    avg_posture_stability_score?: number
    dominant_head_orientation?: string
    dominant_posture_alignment?: string
    observations?: string[]
    suggestions?: string[]
    disclaimer?: string
  }
  areas_for_improvement?: string[]
  sample_improved_answers?: Array<{
    question_number: number
    question_text: string
    improved_answer: string
  }>
  summary: string
  strengths: string[]
  weaknesses: string[]
  recommendations: string[]
  privacy_notice?: string
  questions: QuestionReportItem[]
}

interface FeedbackDashboardProps {
  report: FullReportData
  downloadingPdf?: boolean
  onDownloadPdf: () => void
  onDeleteQuestionRecording?: (questionId: number) => void
  onDeleteSession?: () => void
}

export const FeedbackDashboard: React.FC<FeedbackDashboardProps> = ({
  report,
  downloadingPdf = false,
  onDownloadPdf,
  onDeleteQuestionRecording,
  onDeleteSession
}) => {
  const [expandedQuestion, setExpandedQuestion] = useState<number | null>(
    report.questions.length > 0 ? report.questions[0].question_number : null
  )

  const toggleQuestion = (num: number) => {
    setExpandedQuestion(prev => (prev === num ? null : num))
  }

  const getScoreColor = (val: number) => {
    if (val >= 80) return 'text-emerald-600 dark:text-emerald-400 bg-emerald-500/10 border-emerald-500/25'
    if (val >= 55) return 'text-amber-600 dark:text-amber-400 bg-amber-500/10 border-amber-500/25'
    return 'text-rose-600 dark:text-rose-400 bg-rose-500/10 border-rose-500/25'
  }

  const getBarColor = (valOut10: number) => {
    if (valOut10 >= 8) return 'bg-emerald-500'
    if (valOut10 >= 5.5) return 'bg-amber-500'
    return 'bg-rose-500'
  }

  const starScoreDisplay = report.star_score ?? 70.0
  const relevancePct = report.relevance_score ?? report.overall_score
  const completenessPct = report.completeness_score ?? report.overall_score
  const speaking = report.speaking_metrics || {}
  const visual = report.visual_metrics || {}

  const categoryEntries = [
    { label: 'Relevance', val: report.category_averages?.relevance ?? relevancePct / 10 },
    { label: 'Technical Accuracy', val: report.category_averages?.technical_correctness ?? report.technical_score / 10 },
    { label: 'Conceptual Depth', val: report.category_averages?.conceptual_understanding ?? report.technical_score / 10 },
    { label: 'Completeness', val: report.category_averages?.completeness ?? completenessPct / 10 },
    { label: 'Communication', val: report.category_averages?.communication_quality ?? report.communication_score / 10 },
    { label: 'Answer Structure', val: report.category_averages?.answer_structure ?? report.communication_score / 10 }
  ]

  return (
    <div className="max-w-6xl mx-auto space-y-8 py-6">
      {/* 1. Interview Overview Header */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 border-b border-border pb-6">
        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <span className="px-2.5 py-0.5 bg-primary/10 text-primary border border-primary/20 rounded-md text-xs font-bold uppercase tracking-wider">
              {report.interview_type} Interview Report
            </span>
            {report.experience_level && (
              <span className="px-2.5 py-0.5 bg-muted text-foreground border border-border rounded-md text-xs font-semibold">
                {report.experience_level}
              </span>
            )}
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-foreground">
            {report.role} — Performance Dashboard
          </h1>
          <p className="text-xs text-muted-foreground font-medium flex flex-wrap items-center gap-2">
            <span>{report.company || 'Target Company'}</span>
            <span>•</span>
            <span>Difficulty: {report.difficulty}</span>
            <span>•</span>
            <span>{report.questions.length} Questions Answered</span>
            {report.duration_minutes && (
              <>
                <span>•</span>
                <span>{report.duration_minutes}m Session</span>
              </>
            )}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Link
            to="/interview/history"
            className="inline-flex items-center gap-2 px-3.5 py-2 border border-border bg-card hover:bg-muted text-foreground text-xs font-semibold rounded-lg transition"
          >
            <LayoutDashboard size={15} />
            <span>History</span>
          </Link>
          <button
            onClick={onDownloadPdf}
            disabled={downloadingPdf}
            className="inline-flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground text-xs font-bold rounded-lg hover:bg-opacity-90 transition shadow-md shadow-primary/20 disabled:opacity-50"
          >
            <Download size={15} />
            <span>{downloadingPdf ? 'Generating PDF...' : 'Download PDF Report'}</span>
          </button>
          {onDeleteSession && (
            <button
              type="button"
              onClick={onDeleteSession}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 border border-rose-500/30 bg-rose-500/10 hover:bg-rose-500/20 text-rose-600 dark:text-rose-400 text-xs font-bold rounded-lg transition"
              title="Permanently delete this interview and all stored recordings"
            >
              <Trash2 size={14} />
              <span>Delete Data</span>
            </button>
          )}
        </div>
      </div>

      {/* 2-6. Core Performance Score Cards (Kept strictly independent from CV/Speech framing) */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3.5">
        <div className={`p-4 rounded-2xl border text-center space-y-1.5 ${getScoreColor(report.overall_score)}`}>
          <span className="text-[10px] uppercase font-bold tracking-wider block">Overall Score</span>
          <span className="text-2xl sm:text-3xl font-extrabold block">{report.overall_score.toFixed(0)}%</span>
        </div>
        <div className={`p-4 rounded-2xl border text-center space-y-1.5 ${getScoreColor(report.technical_score)}`}>
          <span className="text-[10px] uppercase font-bold tracking-wider block">Technical Knowledge</span>
          <span className="text-2xl sm:text-3xl font-extrabold block">{report.technical_score.toFixed(0)}%</span>
        </div>
        <div className={`p-4 rounded-2xl border text-center space-y-1.5 ${getScoreColor(relevancePct)}`}>
          <span className="text-[10px] uppercase font-bold tracking-wider block">Answer Relevance</span>
          <span className="text-2xl sm:text-3xl font-extrabold block">{relevancePct.toFixed(0)}%</span>
        </div>
        <div className={`p-4 rounded-2xl border text-center space-y-1.5 ${getScoreColor(report.communication_score)}`}>
          <span className="text-[10px] uppercase font-bold tracking-wider block">Communication</span>
          <span className="text-2xl sm:text-3xl font-extrabold block">{report.communication_score.toFixed(0)}%</span>
        </div>
        <div className={`p-4 rounded-2xl border text-center space-y-1.5 ${getScoreColor(completenessPct)}`}>
          <span className="text-[10px] uppercase font-bold tracking-wider block">Completeness</span>
          <span className="text-2xl sm:text-3xl font-extrabold block">{completenessPct.toFixed(0)}%</span>
        </div>
        <div className={`p-4 rounded-2xl border text-center space-y-1.5 ${getScoreColor(starScoreDisplay)}`}>
          <span className="text-[10px] uppercase font-bold tracking-wider block">STAR Structure</span>
          <span className="text-2xl sm:text-3xl font-extrabold block">{starScoreDisplay.toFixed(0)}%</span>
        </div>
      </div>

      {/* Category-Wise Chart & Executive Appraisal */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Category Breakdown Chart */}
        <div className="lg:col-span-7 p-6 bg-card border border-border rounded-2xl shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-base flex items-center gap-2 text-foreground">
              <BarChart3 size={18} className="text-primary" />
              <span>Category-Wise Rubric Scores</span>
            </h3>
            <span className="text-[11px] font-medium text-muted-foreground">Technical & Content Scale (0–10)</span>
          </div>
          <div className="space-y-3.5">
            {categoryEntries.map((cat, idx) => (
              <div key={idx} className="space-y-1.5">
                <div className="flex justify-between text-xs">
                  <span className="font-semibold text-foreground">{cat.label}</span>
                  <span className="font-bold text-foreground">{cat.val.toFixed(1)} / 10</span>
                </div>
                <div className="w-full h-2.5 bg-muted rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all duration-500 ${getBarColor(cat.val)}`}
                    style={{ width: `${Math.min(100, Math.max(4, cat.val * 10))}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right: Executive Summary */}
        <div className="lg:col-span-5 p-6 bg-card border border-border rounded-2xl shadow-sm flex flex-col justify-between space-y-4">
          <div className="space-y-2.5">
            <h3 className="font-bold text-base flex items-center gap-2 text-foreground">
              <Award size={18} className="text-primary" />
              <span>Executive Appraisal</span>
            </h3>
            <p className="text-sm text-muted-foreground leading-relaxed">
              {report.summary || 'Interview session evaluated across content accuracy, communication clarity, and observable delivery.'}
            </p>
          </div>

          <div className="p-3.5 rounded-xl bg-muted/50 border border-border text-xs text-muted-foreground flex items-start gap-2">
            <Shield size={15} className="text-primary flex-shrink-0 mt-0.5" />
            <span>
              <strong>Fair Evaluation Guarantee:</strong> Technical scores are computed strictly from answer substance and RAG benchmarks, completely independent of camera framing or speech pace.
            </span>
          </div>
        </div>
      </div>

      {/* 7-10. Communication Metrics (Speech) & Visual Analysis Summary (CV) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* 7-9: Audio Communication Analysis */}
        <div className="p-6 bg-card border border-border rounded-2xl shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-base flex items-center gap-2 text-foreground">
              <Mic size={18} className="text-primary" />
              <span>Speech Speed, Fillers &amp; Pause Analysis</span>
            </h3>
            {speaking.pacing_assessment && (
              <span className="px-2.5 py-0.5 rounded-full bg-primary/10 text-primary text-xs font-bold">
                {speaking.pacing_assessment}
              </span>
            )}
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
            <div className="p-3 rounded-xl bg-muted/40 border border-border">
              <span className="text-[11px] text-muted-foreground block">Speaking Speed</span>
              <span className="text-lg font-extrabold text-foreground">{speaking.avg_words_per_minute ?? 0} WPM</span>
            </div>
            <div className="p-3 rounded-xl bg-muted/40 border border-border">
              <span className="text-[11px] text-muted-foreground block">Filler Words</span>
              <span className="text-lg font-extrabold text-foreground">
                {speaking.total_filler_words ?? 0}{' '}
                <span className="text-xs font-medium text-muted-foreground">({speaking.avg_filler_rate_pct ?? 0}%)</span>
              </span>
            </div>
            <div className="p-3 rounded-xl bg-muted/40 border border-border">
              <span className="text-[11px] text-muted-foreground block">Long Pauses (&ge;1.5s)</span>
              <span className="text-lg font-extrabold text-foreground">{speaking.total_long_pauses ?? 0}</span>
            </div>
            <div className="p-3 rounded-xl bg-muted/40 border border-border">
              <span className="text-[11px] text-muted-foreground block">Longest Pause</span>
              <span className="text-lg font-extrabold text-foreground">{speaking.longest_pause_sec ?? 0}s</span>
            </div>
            <div className="p-3 rounded-xl bg-muted/40 border border-border">
              <span className="text-[11px] text-muted-foreground block">Speech Restarts</span>
              <span className="text-lg font-extrabold text-foreground">{speaking.total_speech_interruptions ?? 0}</span>
            </div>
            <div className="p-3 rounded-xl bg-muted/40 border border-border">
              <span className="text-[11px] text-muted-foreground block">Vocal Consistency</span>
              <span className="text-lg font-extrabold text-foreground">{speaking.speaking_consistency_score ?? 0}%</span>
            </div>
          </div>

          {speaking.filler_breakdown && Object.keys(speaking.filler_breakdown).length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5 pt-1">
              <span className="text-xs font-semibold text-muted-foreground mr-1">Fillers Detected:</span>
              {Object.entries(speaking.filler_breakdown).map(([word, count]) => (
                <span key={word} className="px-2 py-0.5 rounded-md bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20 text-xs font-semibold">
                  &ldquo;{word}&rdquo; &times; {count}
                </span>
              ))}
            </div>
          )}

          {speaking.suggestions && speaking.suggestions.length > 0 && (
            <ul className="space-y-1.5 text-xs text-muted-foreground pt-1 border-t border-border">
              {speaking.suggestions.map((s, i) => (
                <li key={i} className="flex items-start gap-2">
                  <Activity size={13} className="text-primary mt-0.5 flex-shrink-0" />
                  <span>{s}</span>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* 10: Observable Visual Communication Indicators */}
        <div className="p-6 bg-card border border-border rounded-2xl shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-base flex items-center gap-2 text-foreground">
              <Eye size={18} className="text-primary" />
              <span>Visual Communication Indicators</span>
            </h3>
            <span className="px-2.5 py-0.5 rounded-full bg-primary/10 text-primary text-xs font-bold">
              {visual.analyzed_videos ? `${visual.avg_visual_presence_score ?? 0}% Framing Score` : 'No Video Analyzed'}
            </span>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
            <div className="p-3 rounded-xl bg-muted/40 border border-border">
              <span className="text-[11px] text-muted-foreground block">Face Visibility</span>
              <span className="text-lg font-extrabold text-foreground">{visual.avg_face_visibility_pct ?? 0}%</span>
            </div>
            <div className="p-3 rounded-xl bg-muted/40 border border-border">
              <span className="text-[11px] text-muted-foreground block">Camera Alignment</span>
              <span className="text-lg font-extrabold text-foreground">{visual.avg_camera_alignment_pct ?? 0}%</span>
            </div>
            <div className="p-3 rounded-xl bg-muted/40 border border-border">
              <span className="text-[11px] text-muted-foreground block">Approx. Gaze Ratio</span>
              <span className="text-lg font-extrabold text-foreground">{visual.avg_camera_gaze_pct ?? 0}%</span>
            </div>
            <div className="p-3 rounded-xl bg-muted/40 border border-border">
              <span className="text-[11px] text-muted-foreground block">Posture Stability</span>
              <span className="text-lg font-extrabold text-foreground">{visual.avg_posture_stability_score ?? 0}%</span>
            </div>
            <div className="p-3 rounded-xl bg-muted/40 border border-border col-span-2">
              <span className="text-[11px] text-muted-foreground block">Dominant Orientation &amp; Posture</span>
              <span className="text-sm font-bold text-foreground truncate block">
                {visual.dominant_head_orientation || 'Not Assessed'} · {visual.dominant_posture_alignment || 'Not Assessed'}
              </span>
            </div>
          </div>

          {visual.suggestions && visual.suggestions.length > 0 && (
            <ul className="space-y-1.5 text-xs text-muted-foreground pt-1 border-t border-border">
              {visual.suggestions.map((s, i) => (
                <li key={i} className="flex items-start gap-2">
                  <span className="text-primary font-bold">→</span>
                  <span>{s}</span>
                </li>
              ))}
            </ul>
          )}

          <p className="text-[11px] text-muted-foreground bg-muted/40 p-2.5 rounded-lg border border-border leading-relaxed">
            <strong>Notice:</strong> {visual.disclaimer || 'Observable camera framing, head orientation, gaze direction, and posture stability only; does not infer psychological confidence, honesty, or emotion.'}
          </p>
        </div>
      </div>

      {/* 11-14. Strengths, Weaknesses, Areas for Improvement, Personalized Improvement Plan */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
        <div className="p-5 bg-card border border-border rounded-2xl space-y-3 shadow-sm">
          <h4 className="font-bold text-sm text-emerald-600 dark:text-emerald-400 flex items-center gap-2">
            <CheckCircle2 size={16} />
            <span>Strengths</span>
          </h4>
          <ul className="space-y-2 text-xs text-muted-foreground">
            {report.strengths.map((str, idx) => (
              <li key={idx} className="flex items-start gap-1.5 leading-relaxed">
                <span className="text-emerald-500 font-bold">•</span>
                <span>{str}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="p-5 bg-card border border-border rounded-2xl space-y-3 shadow-sm">
          <h4 className="font-bold text-sm text-rose-600 dark:text-rose-400 flex items-center gap-2">
            <AlertCircle size={16} />
            <span>Weaknesses</span>
          </h4>
          <ul className="space-y-2 text-xs text-muted-foreground">
            {report.weaknesses.map((weak, idx) => (
              <li key={idx} className="flex items-start gap-1.5 leading-relaxed">
                <span className="text-rose-500 font-bold">•</span>
                <span>{weak}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="p-5 bg-card border border-border rounded-2xl space-y-3 shadow-sm">
          <h4 className="font-bold text-sm text-amber-600 dark:text-amber-400 flex items-center gap-2">
            <Target size={16} />
            <span>Areas for Improvement</span>
          </h4>
          <ul className="space-y-2 text-xs text-muted-foreground">
            {(report.areas_for_improvement && report.areas_for_improvement.length > 0
              ? report.areas_for_improvement
              : report.weaknesses
            ).map((area, idx) => (
              <li key={idx} className="flex items-start gap-1.5 leading-relaxed">
                <span className="text-amber-500 font-bold">•</span>
                <span>{area}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="p-5 bg-card border border-border rounded-2xl space-y-3 shadow-sm">
          <h4 className="font-bold text-sm text-primary flex items-center gap-2">
            <Sparkles size={16} />
            <span>Personalized Action Plan</span>
          </h4>
          <ul className="space-y-2 text-xs text-muted-foreground">
            {report.recommendations.map((rec, idx) => (
              <li key={idx} className="flex items-start gap-1.5 leading-relaxed">
                <span className="text-primary font-bold">{idx + 1}.</span>
                <span>{rec}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* 15. Question-Wise Evaluation & Sample Improved Answers */}
      <div className="space-y-4">
        <h3 className="font-bold text-lg flex items-center gap-2 text-foreground">
          <FileText size={18} className="text-primary" />
          <span>Question-Wise Breakdown &amp; Sample Improved Answers</span>
        </h3>

        <div className="space-y-3">
          {report.questions.map((q) => {
            const isExpanded = expandedQuestion === q.question_number
            const improvedAns = q.evaluation_json?.improved_sample_answer
            return (
              <div key={q.id} className="border border-border rounded-xl bg-card overflow-hidden transition shadow-sm">
                <button
                  onClick={() => toggleQuestion(q.question_number)}
                  className="w-full p-4 text-left flex justify-between items-center hover:bg-muted/50 transition gap-4"
                >
                  <div className="min-w-0">
                    <span className="text-[10px] text-primary uppercase font-bold tracking-wider">
                      Question #{q.question_number}
                    </span>
                    <h4 className="font-bold text-sm text-foreground truncate mt-0.5">{q.question_text}</h4>
                  </div>

                  <div className="flex items-center gap-3 flex-shrink-0">
                    <span
                      className={`px-2.5 py-0.5 rounded-md text-xs font-extrabold ${
                        q.score >= 8
                          ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400'
                          : q.score >= 5.5
                          ? 'bg-amber-500/10 text-amber-600 dark:text-amber-400'
                          : 'bg-rose-500/10 text-rose-600 dark:text-rose-400'
                      }`}
                    >
                      {(q.score ?? 0).toFixed(1)}/10
                    </span>
                    {isExpanded ? <ChevronUp size={16} className="text-foreground" /> : <ChevronDown size={16} className="text-foreground" />}
                  </div>
                </button>

                {isExpanded && (
                  <div className="p-4 sm:p-5 border-t border-border bg-muted/20 space-y-4 text-xs">
                    {q.video_url && (
                      <div className="space-y-1.5">
                        <div className="flex items-center justify-between max-w-md">
                          <span className="text-[10px] text-muted-foreground uppercase font-bold tracking-wider">
                            Private Recording Playback
                          </span>
                          {onDeleteQuestionRecording && (
                            <button
                              type="button"
                              onClick={() => onDeleteQuestionRecording(q.id)}
                              className="inline-flex items-center gap-1 text-[11px] font-semibold text-rose-600 dark:text-rose-400 hover:underline"
                            >
                              <Trash2 size={12} />
                              <span>Delete Recording</span>
                            </button>
                          )}
                        </div>
                        <div className="rounded-xl overflow-hidden bg-black aspect-video max-w-md border border-border shadow-inner">
                          <video src={q.video_url} controls playsInline className="w-full h-full object-contain" />
                        </div>
                      </div>
                    )}

                    {/* Per-question Speech & Visual Badges */}
                    {(q.audio_analytics || q.video_analytics) && (
                      <div className="flex flex-wrap gap-2">
                        {q.audio_analytics && (
                          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-card border border-border text-foreground font-semibold">
                            <Clock size={12} className="text-primary" />
                            <span>{q.audio_analytics.words_per_minute ?? 0} WPM</span>
                            <span className="text-muted-foreground">· {q.audio_analytics.filler_word_count ?? 0} fillers</span>
                            <span className="text-muted-foreground">· {q.audio_analytics.long_pauses_count ?? 0} pauses</span>
                          </span>
                        )}
                        {q.video_analytics && q.video_analytics.status === 'completed' && (
                          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-card border border-border text-foreground font-semibold">
                            <Eye size={12} className="text-primary" />
                            <span>Visibility {q.video_analytics.face_visibility_pct ?? 0}%</span>
                            <span className="text-muted-foreground">· Framing: {q.video_analytics.face_positioning}</span>
                            <span className="text-muted-foreground">· Posture: {q.video_analytics.posture?.shoulder_alignment}</span>
                          </span>
                        )}
                      </div>
                    )}

                    <div>
                      <span className="text-[10px] text-muted-foreground uppercase font-bold tracking-wider block mb-1">
                        Your Submitted Response
                      </span>
                      <div className="p-3 bg-card border border-border rounded-lg text-foreground leading-relaxed whitespace-pre-wrap">
                        {q.user_answer}
                      </div>
                    </div>

                    <div>
                      <span className="text-[10px] text-primary uppercase font-bold tracking-wider block mb-1">
                        AI Detailed Feedback
                      </span>
                      <div className="p-3 bg-primary/5 border border-primary/20 text-foreground rounded-lg leading-relaxed">
                        {q.feedback_text}
                      </div>
                    </div>

                    {improvedAns && (
                      <div>
                        <span className="text-[10px] text-emerald-600 dark:text-emerald-400 uppercase font-bold tracking-wider block mb-1">
                          Sample Improved Benchmark Answer
                        </span>
                        <div className="p-3 bg-emerald-500/5 border border-emerald-500/20 text-foreground rounded-lg leading-relaxed whitespace-pre-wrap">
                          {improvedAns}
                        </div>
                      </div>
                    )}

                    {/* RAG Knowledge Grounding & References */}
                    <div className="p-3 bg-card border border-border rounded-lg space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-foreground flex items-center gap-1.5">
                          <BookOpen size={13} className="text-primary" />
                          <span>Knowledge Base Grounding</span>
                        </span>
                        {q.grounding_mode === 'rag_grounded' ? (
                          <span className="px-2 py-0.5 bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 font-bold rounded text-[10px]">
                            RAG Grounded
                          </span>
                        ) : (
                          <span className="px-2 py-0.5 bg-muted text-muted-foreground rounded text-[10px] font-medium">
                            General Model Knowledge
                          </span>
                        )}
                      </div>

                      {q.retrieved_sources && q.retrieved_sources.length > 0 && (
                        <div className="space-y-1.5 pt-1">
                          {q.retrieved_sources.map((src: any, sIdx: number) => (
                            <div key={sIdx} className="p-2 bg-muted/40 border border-border rounded text-[11px] space-y-0.5">
                              <div className="flex justify-between font-semibold text-foreground">
                                <span>{src.document_name} ({src.category})</span>
                                <span className="text-primary font-mono">{Math.round((src.similarity_score || 0.8) * 100)}% Match</span>
                              </div>
                              <div className="text-muted-foreground font-medium">Topic: {src.topic}</div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}

export default FeedbackDashboard
