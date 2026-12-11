import React, { useState } from 'react'
import {
  CheckCircle2,
  AlertCircle,
  Award,
  BookOpen,
  ArrowRight,
  ChevronDown,
  ChevronUp,
  Play,
  FileText,
  Copy,
  Check,
  Eye,
  Mic,
  Trash2,
  Shield
} from 'lucide-react'

export interface CategoryScoresData {
  relevance?: number
  technical_correctness?: number
  conceptual_understanding?: number
  completeness?: number
  communication_quality?: number
  answer_structure?: number
}

export interface RetrievedSourceData {
  document_name: string
  category: string
  topic: string
  similarity_score: number
  snippet: string
}

export interface AnswerFeedbackProps {
  questionId?: number
  questionNumber: number
  questionText: string
  videoUrl?: string | null
  audioUrl?: string | null
  transcript: string
  transcriptionStatus?: string
  overallScore: number
  categoryScores?: CategoryScoresData
  videoAnalytics?: any
  audioAnalytics?: any
  strengths: string[]
  weaknesses: string[]
  missingConcepts: string[]
  suggestions: string[]
  improvedSampleAnswer?: string
  summary?: string
  groundingMode?: string
  retrievedSources?: RetrievedSourceData[]
  isLastQuestion: boolean
  onDeleteRecording?: (questionId: number) => void
  onNextQuestion: () => void
  onFinishInterview: () => void
}

export const AnswerFeedback: React.FC<AnswerFeedbackProps> = ({
  questionId,
  questionNumber,
  questionText,
  videoUrl,
  audioUrl,
  transcript,
  transcriptionStatus,
  overallScore,
  categoryScores,
  videoAnalytics,
  audioAnalytics,
  strengths,
  weaknesses,
  missingConcepts,
  suggestions,
  improvedSampleAnswer,
  summary,
  groundingMode = 'general_knowledge',
  retrievedSources = [],
  isLastQuestion,
  onDeleteRecording,
  onNextQuestion,
  onFinishInterview
}) => {
  const [copied, setCopied] = useState(false)
  const [showIdealAnswer, setShowIdealAnswer] = useState(true)
  const [showSources, setShowSources] = useState(false)

  const handleCopyTranscript = () => {
    if (!transcript) return
    navigator.clipboard.writeText(transcript)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  // Score color helper
  const getScoreColor = (score: number) => {
    if (score >= 8.0) return 'text-emerald-500 bg-emerald-500/10 border-emerald-500/30'
    if (score >= 6.0) return 'text-amber-500 bg-amber-500/10 border-amber-500/30'
    return 'text-rose-500 bg-rose-500/10 border-rose-500/30'
  }

  const getProgressColor = (score: number) => {
    if (score >= 8.0) return 'bg-emerald-500'
    if (score >= 6.0) return 'bg-amber-500'
    return 'bg-rose-500'
  }

  const categories = [
    { label: 'Relevance', score: categoryScores?.relevance ?? overallScore },
    { label: 'Technical Correctness', score: categoryScores?.technical_correctness ?? overallScore },
    { label: 'Conceptual Understanding', score: categoryScores?.conceptual_understanding ?? overallScore },
    { label: 'Completeness', score: categoryScores?.completeness ?? overallScore },
    { label: 'Communication Quality', score: categoryScores?.communication_quality ?? overallScore },
    { label: 'Answer Structure', score: categoryScores?.answer_structure ?? overallScore }
  ]

  return (
    <div className="bg-card border border-border rounded-2xl p-6 sm:p-7 shadow-sm space-y-6 animate-fade-in">
      {/* Header with Question and Overall Score */}
      <div className="flex flex-col md:flex-row md:items-start justify-between gap-4 pb-5 border-b border-border">
        <div className="space-y-1.5 flex-1">
          <div className="flex items-center gap-2">
            <span className="px-2.5 py-0.5 bg-primary/10 text-primary border border-primary/20 rounded-md text-xs font-bold uppercase tracking-wider">
              Question #{questionNumber} Evaluated
            </span>
            {transcriptionStatus && (
              <span className="px-2 py-0.5 bg-muted text-muted-foreground rounded text-[11px] font-medium">
                STT: {transcriptionStatus}
              </span>
            )}
          </div>
          <h3 className="text-base sm:text-lg font-bold text-foreground leading-snug">
            {questionText}
          </h3>
        </div>

        {/* Overall Score Badge */}
        <div className={`flex flex-col items-center justify-center p-3 rounded-2xl border ${getScoreColor(overallScore)} min-w-[110px]`}>
          <span className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground">Overall Score</span>
          <div className="flex items-baseline gap-1 mt-0.5">
            <span className="text-2xl font-black">{overallScore.toFixed(1)}</span>
            <span className="text-xs font-semibold text-muted-foreground">/ 10</span>
          </div>
        </div>
      </div>

      {/* Grid: Video Recording Player & Transcribed Speech */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {/* Left: Recorded Video Preview */}
        {videoUrl ? (
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
                <Play className="w-3.5 h-3.5 text-primary" />
                <span>Your Video Recording</span>
              </span>
              {questionId && onDeleteRecording && (
                <button
                  type="button"
                  onClick={() => onDeleteRecording(questionId)}
                  className="inline-flex items-center gap-1 text-[11px] font-semibold text-rose-600 dark:text-rose-400 hover:underline"
                  title="Permanently delete this video recording from server storage"
                >
                  <Trash2 className="w-3 h-3" />
                  <span>Delete Video</span>
                </button>
              )}
            </div>
            <div className="rounded-xl overflow-hidden bg-black aspect-video border border-border shadow-inner">
              <video
                src={videoUrl}
                controls
                playsInline
                className="w-full h-full object-contain"
              />
            </div>
          </div>
        ) : (
          <div className="space-y-2">
            <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
              Audio / Media Status
            </span>
            {audioUrl ? (
              <audio controls src={audioUrl} className="w-full mt-2" />
            ) : (
              <div className="p-4 bg-muted/40 border border-border rounded-xl text-xs text-muted-foreground">
                No raw video stored (text response or media discarded per privacy preference).
              </div>
            )}
          </div>
        )}

        {/* Right: AI Transcribed Answer */}
        <div className="space-y-2 flex flex-col">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
              <FileText className="w-3.5 h-3.5 text-primary" />
              <span>Transcribed Answer</span>
            </span>
            <button
              onClick={handleCopyTranscript}
              className="inline-flex items-center gap-1 text-[11px] text-muted-foreground hover:text-foreground transition"
              title="Copy transcript"
            >
              {copied ? <Check className="w-3 h-3 text-emerald-500" /> : <Copy className="w-3 h-3" />}
              <span>{copied ? 'Copied' : 'Copy'}</span>
            </button>
          </div>
          <div className="p-4 bg-muted/20 border border-border rounded-xl text-xs sm:text-sm text-foreground leading-relaxed flex-1 overflow-y-auto max-h-[220px] whitespace-pre-wrap">
            {transcript || '[No transcribed text captured]'}
          </div>
        </div>
      </div>

      {/* Summary Appraisal */}
      {summary && (
        <div className="p-4 bg-primary/5 border border-primary/20 rounded-xl space-y-1">
          <span className="text-xs font-bold text-primary uppercase tracking-wider block">
            AI Coach Appraisal
          </span>
          <p className="text-xs sm:text-sm text-muted-foreground leading-relaxed">{summary}</p>
        </div>
      )}

      {/* Category-Wise Scores Grid */}
      <div className="space-y-3 pt-2">
        <h4 className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
          Evaluation Rubrics Breakdown
        </h4>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {categories.map((cat, idx) => (
            <div key={idx} className="p-3 bg-muted/20 border border-border rounded-xl space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-foreground">{cat.label}</span>
                <span className="font-bold text-foreground">{cat.score.toFixed(1)} / 10</span>
              </div>
              <div className="w-full bg-muted rounded-full h-1.5 overflow-hidden">
                <div
                  className={`h-1.5 rounded-full transition-all duration-500 ${getProgressColor(cat.score)}`}
                  style={{ width: `${Math.min(100, Math.max(5, cat.score * 10))}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Observable Speech & Computer Vision Analytics (Strictly Separated from Technical Score) */}
      {(audioAnalytics || (videoAnalytics && videoAnalytics.status === 'completed')) && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
          {audioAnalytics && (
            <div className="p-4 rounded-xl border border-border bg-muted/30 space-y-2.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-foreground uppercase tracking-wider flex items-center gap-1.5">
                  <Mic className="w-4 h-4 text-primary" />
                  <span>Speech Delivery Metrics</span>
                </span>
                <span className="text-[11px] font-bold px-2 py-0.5 rounded bg-primary/10 text-primary">
                  {audioAnalytics.pacing_label || 'Analyzed'}
                </span>
              </div>
              <div className="grid grid-cols-3 gap-2 text-center text-xs">
                <div className="p-2 bg-card border border-border rounded-lg">
                  <span className="text-[10px] text-muted-foreground block">Pace</span>
                  <span className="font-extrabold text-foreground">{audioAnalytics.words_per_minute ?? 0} WPM</span>
                </div>
                <div className="p-2 bg-card border border-border rounded-lg">
                  <span className="text-[10px] text-muted-foreground block">Fillers</span>
                  <span className="font-extrabold text-foreground">{audioAnalytics.filler_word_count ?? 0}</span>
                </div>
                <div className="p-2 bg-card border border-border rounded-lg">
                  <span className="text-[10px] text-muted-foreground block">Long Pauses</span>
                  <span className="font-extrabold text-foreground">{audioAnalytics.long_pauses_count ?? 0}</span>
                </div>
              </div>
              {audioAnalytics.suggestions?.length > 0 && (
                <p className="text-[11px] text-muted-foreground leading-relaxed">
                  {audioAnalytics.suggestions[0]}
                </p>
              )}
            </div>
          )}

          {videoAnalytics && videoAnalytics.status === 'completed' && (
            <div className="p-4 rounded-xl border border-border bg-muted/30 space-y-2.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-foreground uppercase tracking-wider flex items-center gap-1.5">
                  <Eye className="w-4 h-4 text-primary" />
                  <span>Observable Visual Framing</span>
                </span>
                <span className="text-[11px] font-bold px-2 py-0.5 rounded bg-primary/10 text-primary">
                  {videoAnalytics.face_positioning || 'Detected'}
                </span>
              </div>
              <div className="grid grid-cols-3 gap-2 text-center text-xs">
                <div className="p-2 bg-card border border-border rounded-lg">
                  <span className="text-[10px] text-muted-foreground block">Visibility</span>
                  <span className="font-extrabold text-foreground">{videoAnalytics.face_visibility_pct ?? 0}%</span>
                </div>
                <div className="p-2 bg-card border border-border rounded-lg">
                  <span className="text-[10px] text-muted-foreground block">Cam Gaze</span>
                  <span className="font-extrabold text-foreground">{videoAnalytics.camera_gaze_pct ?? 0}%</span>
                </div>
                <div className="p-2 bg-card border border-border rounded-lg">
                  <span className="text-[10px] text-muted-foreground block">Posture</span>
                  <span className="font-extrabold text-foreground">{videoAnalytics.posture?.posture_stability_score ?? 0}%</span>
                </div>
              </div>
              <p className="text-[10px] text-muted-foreground flex items-start gap-1 leading-snug">
                <Shield className="w-3 h-3 mt-0.5 flex-shrink-0 text-primary" />
                <span>Tracks framing, orientation, and posture stability only—not confidence or emotional state.</span>
              </p>
            </div>
          )}
        </div>
      )}

      {/* Strengths & Areas of Improvement */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
        {/* Strengths */}
        <div className="p-4 rounded-xl border border-emerald-500/20 bg-emerald-500/5 space-y-2.5">
          <div className="flex items-center gap-1.5 text-xs font-bold text-emerald-500 uppercase tracking-wider">
            <CheckCircle2 className="w-4 h-4" />
            <span>Demonstrated Strengths</span>
          </div>
          {strengths.length > 0 ? (
            <ul className="space-y-1.5 text-xs text-foreground">
              {strengths.map((str, i) => (
                <li key={i} className="flex items-start gap-2">
                  <span className="text-emerald-500 font-bold">•</span>
                  <span>{str}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-muted-foreground">No specific strengths recorded.</p>
          )}
        </div>

        {/* Areas of Improvement */}
        <div className="p-4 rounded-xl border border-amber-500/20 bg-amber-500/5 space-y-2.5">
          <div className="flex items-center gap-1.5 text-xs font-bold text-amber-500 uppercase tracking-wider">
            <AlertCircle className="w-4 h-4" />
            <span>Areas for Improvement</span>
          </div>
          {weaknesses.length > 0 ? (
            <ul className="space-y-1.5 text-xs text-foreground">
              {weaknesses.map((w, i) => (
                <li key={i} className="flex items-start gap-2">
                  <span className="text-amber-500 font-bold">•</span>
                  <span>{w}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-muted-foreground">Keep maintaining your current response structure.</p>
          )}
        </div>
      </div>

      {/* Missing Concepts Pills */}
      {missingConcepts && missingConcepts.length > 0 && (
        <div className="space-y-2 pt-2">
          <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground block">
            Missing Important Concepts
          </span>
          <div className="flex flex-wrap gap-2">
            {missingConcepts.map((concept, idx) => (
              <span
                key={idx}
                className="px-3 py-1 bg-rose-500/10 border border-rose-500/20 text-rose-600 dark:text-rose-400 rounded-lg text-xs font-medium"
              >
                {concept}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Actionable Suggestions */}
      {suggestions && suggestions.length > 0 && (
        <div className="space-y-2 pt-2">
          <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground block">
            Actionable Suggestions for Next Attempt
          </span>
          <ul className="space-y-1.5 text-xs text-muted-foreground">
            {suggestions.map((sug, i) => (
              <li key={i} className="flex items-start gap-2">
                <span className="text-primary font-bold">→</span>
                <span>{sug}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Foldable Ideal Benchmark Answer */}
      {improvedSampleAnswer && (
        <div className="pt-2 border-t border-border">
          <button
            onClick={() => setShowIdealAnswer(prev => !prev)}
            className="w-full flex items-center justify-between p-3.5 bg-primary/10 hover:bg-primary/15 border border-primary/20 rounded-xl text-primary text-xs font-bold transition"
          >
            <div className="flex items-center gap-2">
              <BookOpen className="w-4 h-4" />
              <span>Model Benchmark Answer (Study Exemplar)</span>
            </div>
            {showIdealAnswer ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </button>

          {showIdealAnswer && (
            <div className="mt-2 p-4 bg-muted/20 border border-border rounded-xl text-xs sm:text-sm text-foreground leading-relaxed whitespace-pre-wrap animate-fade-in">
              {improvedSampleAnswer}
            </div>
          )}
        </div>
      )}

      {/* RAG Knowledge Grounding & Source Transparency */}
      <div className="pt-2 border-t border-border space-y-2">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">Evaluation Grounding:</span>
            {groundingMode === 'rag_grounded' ? (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/30">
                <BookOpen className="w-3 h-3" />
                RAG Knowledge Base Grounded
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium bg-secondary text-muted-foreground border border-border">
                General Model Knowledge
              </span>
            )}
          </div>

          {retrievedSources && retrievedSources.length > 0 && (
            <button
              onClick={() => setShowSources(prev => !prev)}
              className="text-xs text-primary hover:underline font-semibold flex items-center gap-1"
            >
              <span>{retrievedSources.length} Reference {retrievedSources.length === 1 ? 'Source' : 'Sources'}</span>
              {showSources ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
            </button>
          )}
        </div>

        {showSources && retrievedSources && retrievedSources.length > 0 && (
          <div className="mt-2 space-y-2 p-3 bg-secondary/30 border border-border/80 rounded-xl text-xs animate-fade-in">
            {retrievedSources.map((src, i) => (
              <div key={i} className="p-2.5 bg-background/50 border border-border/60 rounded-lg space-y-1">
                <div className="flex items-center justify-between font-semibold text-foreground">
                  <span>📄 {src.document_name} <span className="text-muted-foreground font-normal">({src.category})</span></span>
                  <span className="text-xs text-primary font-mono font-medium">
                    Match: {Math.round(src.similarity_score * 100)}%
                  </span>
                </div>
                <div className="text-muted-foreground font-medium text-xs">Topic: {src.topic}</div>
                <p className="text-muted-foreground/80 italic text-[11px] line-clamp-2">
                  "{src.snippet}"
                </p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Navigation & Action Footer */}
      <div className="flex items-center justify-end gap-3 pt-4 border-t border-border">
        {isLastQuestion ? (
          <button
            onClick={onFinishInterview}
            className="inline-flex items-center gap-2 px-6 py-2.5 bg-primary hover:bg-opacity-95 text-primary-foreground font-bold text-xs rounded-xl transition shadow-md shadow-primary/20"
          >
            <Award className="w-4 h-4" />
            <span>Complete Interview & View Final Report</span>
          </button>
        ) : (
          <button
            onClick={onNextQuestion}
            className="inline-flex items-center gap-2 px-6 py-2.5 bg-primary hover:bg-opacity-95 text-primary-foreground font-bold text-xs rounded-xl transition shadow-md shadow-primary/20"
          >
            <span>Proceed to Next Question</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        )}
      </div>
    </div>
  )
}

export default AnswerFeedback
