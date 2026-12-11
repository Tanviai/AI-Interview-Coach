import React, { useState, useEffect } from 'react'
import { useParams, useNavigate, useLocation } from 'react-router-dom'
import {
  Clock,
  ShieldAlert,
  Send,
  FileText,
  ChevronLeft,
  ChevronRight,
  CheckCircle,
  Video,
  Edit3
} from 'lucide-react'
import api from '../services/api'
import VideoRecorder from '../components/interview/VideoRecorder'
import AnswerFeedback from '../components/interview/AnswerFeedback'
import VoiceInterviewer from '../components/interview/VoiceInterviewer'

interface QuestionItem {
  id: number
  question_number: number
  question_text: string
  question_audio_url?: string | null
  is_follow_up?: boolean
  follow_up_context?: string | null
  user_answer: string | null
  feedback_text: string | null
  video_url?: string | null
  audio_url?: string | null
  transcription_status?: string | null
  score?: number | null
  evaluation_json?: any
  video_analytics?: any
  audio_analytics?: any
  grounding_mode?: string | null
  retrieved_sources?: any[] | null
  star_analysis?: {
    star_score: number
    missing_sections: string[]
    improved_version?: string
  }
}

export default function InterviewRoom() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const location = useLocation()

  // Metadata states
  const [role, setRole] = useState('Developer')
  const [company, setCompany] = useState('Company')
  const [difficulty, setDifficulty] = useState('Medium')
  const [experienceLevel, setExperienceLevel] = useState('Mid-level')
  const [persona, setPersona] = useState('Friendly Mentor')
  const [totalQuestions, setTotalQuestions] = useState(3)
  
  // Live Interview states
  const [questions, setQuestions] = useState<QuestionItem[]>([])
  const [currentIndex, setCurrentIndex] = useState(0)
  const [answerText, setAnswerText] = useState('')
  const [answerMode, setAnswerMode] = useState<'video' | 'text'>('video')
  
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  
  // Countdown Timer
  const [secondsRemaining, setSecondsRemaining] = useState(15 * 60)
  const [scratchNotes, setScratchNotes] = useState('')

  // 1. Fetch or restore session details
  const fetchSessionDetails = async () => {
    setLoading(true)
    setError(null)
    try {
      const response = await api.get(`/interview/session/${id}`)
      const s = response.data
      
      setRole(s.role)
      setCompany(s.company || 'Company')
      setDifficulty(s.difficulty)
      setExperienceLevel(s.experience_level || 'Mid-level')
      setPersona(s.persona || 'Friendly Mentor')
      setTotalQuestions(s.total_questions)
      setSecondsRemaining((s.duration_minutes || 15) * 60)
      setQuestions(s.questions)
      
      // Index of first unanswered question or last question
      const unansweredIdx = s.questions.findIndex((q: any) => q.user_answer === null)
      if (unansweredIdx !== -1) {
        setCurrentIndex(unansweredIdx)
      } else {
        setCurrentIndex(Math.max(0, s.questions.length - 1))
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || "Could not retrieve interview session context.")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (location.state && location.state.questionId) {
      const s = location.state
      setRole(s.role)
      setCompany(s.company)
      setDifficulty(s.difficulty)
      setExperienceLevel(s.experienceLevel || 'Mid-level')
      setPersona(s.persona || 'Friendly Mentor')
      setTotalQuestions(s.totalQuestions || 3)
      const dur = s.duration || 15
      setSecondsRemaining(dur * 60)
      setQuestions([{
        id: s.questionId,
        question_number: 1,
        question_text: s.firstQuestion,
        question_audio_url: s.firstQuestionAudioUrl,
        is_follow_up: false,
        follow_up_context: null,
        user_answer: null,
        feedback_text: null
      }])
      setCurrentIndex(0)
      setLoading(false)
    } else {
      fetchSessionDetails()
    }
  }, [id])

  // Countdown timer effect
  useEffect(() => {
    const timer = setInterval(() => {
      setSecondsRemaining(prev => {
        if (prev <= 1) {
          clearInterval(timer)
          return 0
        }
        return prev - 1
      })
    }, 1000)
    return () => clearInterval(timer)
  }, [])

  const formatCountdown = (totalSecs: number) => {
    const mins = Math.floor(totalSecs / 60)
    const secs = totalSecs % 60
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
  }

  const currentQ = questions[currentIndex]
  const isCurrentAnswered = currentQ?.user_answer !== null

  // Keep answerText synced when navigating
  useEffect(() => {
    if (currentQ) {
      setAnswerText(currentQ.user_answer || '')
    }
  }, [currentIndex, questions])

  // 2. Video Upload Success Handler
  const handleVideoUploadSuccess = (data: any) => {
    if (!currentQ) return

    const {
      video_url,
      audio_url,
      transcript,
      transcription_status,
      evaluation,
      is_finished,
      next_question,
      next_question_id,
      next_question_audio_url,
      is_follow_up,
      follow_up_context
    } = data

    // Update current question
    const updatedQuestions = [...questions]
    updatedQuestions[currentIndex] = {
      ...currentQ,
      user_answer: transcript,
      video_url: video_url,
      audio_url: audio_url,
      transcription_status: transcription_status,
      score: evaluation?.overall_score || 7.0,
      feedback_text: evaluation?.summary || 'Response evaluated.',
      evaluation_json: evaluation,
      video_analytics: data.video_analytics,
      audio_analytics: data.audio_analytics,
      grounding_mode: data.grounding_mode || evaluation?.grounding_mode,
      retrieved_sources: data.retrieved_sources || evaluation?.retrieved_sources
    }

    if (!is_finished && next_question && next_question_id) {
      const nextQ: QuestionItem = {
        id: next_question_id,
        question_number: currentQ.question_number + 1,
        question_text: next_question,
        question_audio_url: next_question_audio_url,
        is_follow_up: is_follow_up || false,
        follow_up_context: follow_up_context,
        user_answer: null,
        feedback_text: null
      }
      updatedQuestions.push(nextQ)
    }

    setQuestions(updatedQuestions)
  }

  // 3. Text Answer Submit Handler
  const handleTextAnswerSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!answerText.trim() || !currentQ || submitting || isCurrentAnswered) return
    
    setSubmitting(true)
    setError(null)

    try {
      const response = await api.post(`/interview/session/${id}/answer`, {
        question_id: currentQ.id,
        answer: answerText
      })

      const {
        is_finished,
        next_question,
        next_question_id,
        next_question_audio_url,
        is_follow_up,
        follow_up_context,
        evaluation_summary,
        evaluation_result,
        score,
        star_analysis,
        grounding_mode,
        retrieved_sources
      } = response.data

      const updatedQuestions = [...questions]
      updatedQuestions[currentIndex] = {
        ...currentQ,
        user_answer: answerText,
        score: score,
        feedback_text: evaluation_summary,
        evaluation_json: evaluation_result,
        star_analysis: star_analysis,
        grounding_mode: grounding_mode || evaluation_result?.grounding_mode,
        retrieved_sources: retrieved_sources || evaluation_result?.retrieved_sources
      }

      if (is_finished) {
        setQuestions(updatedQuestions)
        setSubmitting(false)
        handleFinishInterview()
      } else if (next_question && next_question_id) {
        const nextQ: QuestionItem = {
          id: next_question_id,
          question_number: currentQ.question_number + 1,
          question_text: next_question,
          question_audio_url: next_question_audio_url,
          is_follow_up: is_follow_up || false,
          follow_up_context: follow_up_context,
          user_answer: null,
          feedback_text: null
        }
        updatedQuestions.push(nextQ)
        setQuestions(updatedQuestions)
        setCurrentIndex(updatedQuestions.length - 1)
        setAnswerText('')
        setSubmitting(false)
      } else {
        setQuestions(updatedQuestions)
        setSubmitting(false)
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || "Failed to submit answer. Try again.")
      setSubmitting(false)
    }
  }

  // 4. Conclude Interview and Navigate to Report
  const handleFinishInterview = async () => {
    setSubmitting(true)
    setError(null)
    try {
      const response = await api.post(`/interview/session/${id}/finish`)
      navigate(`/interview/report/${id}`, { state: { report: response.data } })
    } catch (err: any) {
      setError(err.response?.data?.detail || "Failed to finalize report.")
      setSubmitting(false)
    }
  }

  // Delete recording handler (Feature 9)
  const handleDeleteRecording = async (qId: number) => {
    if (!window.confirm('Permanently delete this recording file? Analytics and transcripts will remain.')) return
    try {
      await api.delete(`/interview/question/${qId}/recording`)
      setQuestions(prev => prev.map(q => q.id === qId ? { ...q, video_url: null, audio_url: null } : q))
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to delete recording.')
    }
  }

  if (loading) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center">
        <div className="flex flex-col items-center space-y-4">
          <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin"></div>
          <p className="text-sm font-medium text-muted-foreground">Loading interview environment...</p>
        </div>
      </div>
    )
  }

  const answeredCount = questions.filter(q => q.user_answer !== null).length
  const progressPercent = Math.min(100, Math.round((answeredCount / totalQuestions) * 100))
  const isLastQuestion = currentIndex >= totalQuestions - 1

  return (
    <div className="max-w-6xl mx-auto space-y-6 py-4">
      {/* Top Header with Timer & Progress */}
      <div className="bg-card border border-border p-4 sm:p-5 rounded-2xl shadow-sm space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="px-3 py-1 bg-primary/10 text-primary border border-primary/20 rounded-md text-xs font-bold uppercase tracking-wider">
              {role}
            </span>
            <span className="text-xs text-muted-foreground font-semibold">
              at {company} ({experienceLevel} • {difficulty})
            </span>
          </div>

          <div className="flex items-center gap-4">
            {/* Timer */}
            <div className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold ${
              secondsRemaining < 180 ? 'bg-rose-500/10 text-rose-500' : 'bg-muted text-foreground'
            }`}>
              <Clock size={14} />
              <span>Time Left: {formatCountdown(secondsRemaining)}</span>
            </div>

            {/* Finish Button */}
            <button
              onClick={handleFinishInterview}
              disabled={submitting || answeredCount === 0}
              className="px-3.5 py-1.5 bg-destructive/10 hover:bg-destructive/20 text-destructive text-xs font-bold rounded-lg transition disabled:opacity-40"
            >
              Finish Interview
            </button>
          </div>
        </div>

        {/* Visual Progress Bar */}
        <div className="space-y-1.5">
          <div className="flex justify-between text-xs text-muted-foreground font-medium">
            <span>Progress: Question {currentIndex + 1} of {totalQuestions}</span>
            <span>{answeredCount} Answered ({progressPercent}%)</span>
          </div>
          <div className="w-full bg-muted/40 rounded-full h-2 overflow-hidden">
            <div
              className="bg-primary h-2 transition-all duration-500 ease-out rounded-full"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-destructive/10 border border-destructive/20 text-destructive text-xs rounded-xl flex items-center gap-2.5">
          <ShieldAlert size={16} />
          <span>{error}</span>
        </div>
      )}

      {/* Main Grid: Left Area (AI Voice Interviewer & Input/Feedback) & Right Area (Tracker & Notes) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left 2 Cols: Active Question & Input/Feedback */}
        <div className="lg:col-span-2 space-y-6">
          {currentQ ? (
            isCurrentAnswered ? (
              /* Already answered: show clean AnswerFeedback component */
              <AnswerFeedback
                questionId={currentQ.id}
                questionNumber={currentQ.question_number}
                questionText={currentQ.question_text}
                videoUrl={currentQ.video_url}
                audioUrl={currentQ.audio_url}
                transcript={currentQ.user_answer || ''}
                transcriptionStatus={currentQ.transcription_status || undefined}
                overallScore={currentQ.score || 7.0}
                categoryScores={currentQ.evaluation_json?.category_scores}
                videoAnalytics={currentQ.video_analytics}
                audioAnalytics={currentQ.audio_analytics}
                strengths={currentQ.evaluation_json?.strengths || []}
                weaknesses={currentQ.evaluation_json?.weaknesses || []}
                missingConcepts={currentQ.evaluation_json?.missing_concepts || []}
                suggestions={currentQ.evaluation_json?.suggestions || []}
                improvedSampleAnswer={currentQ.evaluation_json?.improved_sample_answer}
                summary={currentQ.feedback_text || undefined}
                groundingMode={currentQ.grounding_mode || currentQ.evaluation_json?.grounding_mode}
                retrievedSources={currentQ.retrieved_sources || currentQ.evaluation_json?.retrieved_sources}
                isLastQuestion={isLastQuestion}
                onDeleteRecording={handleDeleteRecording}
                onNextQuestion={() => setCurrentIndex(prev => Math.min(questions.length - 1, prev + 1))}
                onFinishInterview={handleFinishInterview}
              />
            ) : (
              /* Unanswered: Voice Interviewer + Mode Tabs + Video/Text Input */
              <div className="space-y-6">
                {/* AI Voice Interviewer Spoken Question Component */}
                <VoiceInterviewer
                  questionNumber={currentQ.question_number}
                  questionText={currentQ.question_text}
                  audioUrl={currentQ.question_audio_url}
                  persona={persona}
                  isFollowUp={currentQ.is_follow_up}
                  followUpContext={currentQ.follow_up_context}
                  autoPlay={true}
                />

                {/* Response Area */}
                <div className="bg-card border border-border p-6 rounded-2xl shadow-sm space-y-6">
                  {/* Answering Mode Selector Tabs */}
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2 p-1 bg-muted/40 rounded-xl border border-border">
                      <button
                        type="button"
                        onClick={() => setAnswerMode('video')}
                        className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-bold transition ${
                          answerMode === 'video'
                            ? 'bg-primary text-primary-foreground shadow-sm'
                            : 'text-muted-foreground hover:text-foreground'
                        }`}
                      >
                        <Video className="w-3.5 h-3.5" />
                        <span>Video Response (Webcam & Mic)</span>
                      </button>

                      <button
                        type="button"
                        onClick={() => setAnswerMode('text')}
                        className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-bold transition ${
                          answerMode === 'text'
                            ? 'bg-primary text-primary-foreground shadow-sm'
                            : 'text-muted-foreground hover:text-foreground'
                        }`}
                      >
                        <Edit3 className="w-3.5 h-3.5" />
                        <span>Text Response (Type Answer)</span>
                      </button>
                    </div>

                    <span className="text-xs text-muted-foreground font-medium hidden sm:inline">
                      Listen to question, then answer
                    </span>
                  </div>

                  {/* Active Answering Mode Component */}
                  {answerMode === 'video' ? (
                    <VideoRecorder
                      questionId={currentQ.id}
                      onUploadSuccess={handleVideoUploadSuccess}
                    />
                  ) : (
                    <form onSubmit={handleTextAnswerSubmit} className="space-y-4">
                      <div className="space-y-2">
                        <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider block">
                          Your Written Answer
                        </label>
                        <textarea
                          value={answerText}
                          onChange={(e) => setAnswerText(e.target.value)}
                          disabled={submitting}
                          rows={8}
                          placeholder="Structure your answer clearly. For behavioral questions, follow the STAR approach (Situation, Task, Action, Result). For technical questions, discuss concepts, trade-offs, and edge cases..."
                          className="w-full p-4 border border-border bg-input/40 placeholder-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary rounded-xl text-sm transition"
                          required
                        />
                        <div className="flex justify-between items-center text-xs text-muted-foreground px-1">
                          <span>Provide detailed answers to maximize your score.</span>
                          <span>Characters: {answerText.length}</span>
                        </div>
                      </div>

                      <div className="flex justify-end">
                        <button
                          type="submit"
                          disabled={submitting || !answerText.trim()}
                          className="inline-flex items-center gap-2 px-6 py-2.5 bg-primary text-primary-foreground font-bold rounded-lg text-sm hover:bg-opacity-95 transition shadow-md shadow-primary/20 disabled:opacity-50"
                        >
                          {submitting ? (
                            <div className="w-5 h-5 border-2 border-primary-foreground border-t-transparent rounded-full animate-spin" />
                          ) : (
                            <>
                              <span>Submit & Evaluate</span>
                              <Send size={15} />
                            </>
                          )}
                        </button>
                      </div>
                    </form>
                  )}

                  {/* Navigation Controls */}
                  <div className="flex items-center justify-between border-t border-border pt-4">
                    <button
                      type="button"
                      onClick={() => setCurrentIndex(prev => Math.max(0, prev - 1))}
                      disabled={currentIndex === 0}
                      className="inline-flex items-center gap-1.5 px-4 py-2 border border-border bg-card hover:bg-muted text-xs font-semibold rounded-lg transition disabled:opacity-30"
                    >
                      <ChevronLeft size={15} />
                      <span>Previous Question</span>
                    </button>

                    <span className="text-xs text-muted-foreground">
                      {currentIndex + 1} / {questions.length}
                    </span>

                    <button
                      type="button"
                      onClick={() => setCurrentIndex(prev => Math.min(questions.length - 1, prev + 1))}
                      disabled={currentIndex >= questions.length - 1}
                      className="inline-flex items-center gap-1.5 px-4 py-2 border border-border bg-card hover:bg-muted text-xs font-semibold rounded-lg transition disabled:opacity-30"
                    >
                      <span>Next Question</span>
                      <ChevronRight size={15} />
                    </button>
                  </div>
                </div>
              </div>
            )
          ) : null}
        </div>

        {/* Right 1 Col: Question Tracker & Scratchpad */}
        <div className="space-y-6">
          {/* Question List Tracker */}
          <div className="p-5 bg-card border border-border rounded-2xl shadow-sm space-y-3">
            <h3 className="font-bold text-sm border-b border-border pb-2">Questions Overview</h3>
            <div className="space-y-2">
              {questions.map((q, idx) => {
                const isCurrent = idx === currentIndex
                const isAnswered = q.user_answer !== null
                return (
                  <button
                    key={q.id}
                    onClick={() => setCurrentIndex(idx)}
                    className={`w-full text-left p-3 rounded-xl border text-xs transition flex items-center justify-between gap-2 ${
                      isCurrent
                        ? 'border-primary bg-primary/10 text-primary font-bold'
                        : isAnswered
                        ? 'border-border bg-muted/20 text-muted-foreground hover:bg-muted/40'
                        : 'border-border bg-card text-foreground hover:border-primary/40'
                    }`}
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-1">
                        <span className="font-bold">Q{q.question_number}</span>
                        {q.is_follow_up && (
                          <span className="px-1.5 py-0.2 bg-amber-500/10 text-amber-500 text-[9px] rounded font-semibold">Follow-up</span>
                        )}
                      </div>
                      <p className="truncate text-muted-foreground mt-0.5">{q.question_text}</p>
                    </div>
                    {isAnswered ? (
                      <CheckCircle size={14} className="text-emerald-500 flex-shrink-0" />
                    ) : (
                      <span className="text-[10px] text-muted-foreground uppercase flex-shrink-0">Pending</span>
                    )}
                  </button>
                )
              })}
            </div>
          </div>

          {/* Local Scratchpad */}
          <div className="p-5 bg-card border border-border rounded-2xl shadow-sm space-y-3">
            <h3 className="font-bold text-sm border-b border-border pb-2 flex items-center gap-1.5">
              <FileText size={15} className="text-primary" />
              <span>Notes Scratchpad</span>
            </h3>
            <textarea
              value={scratchNotes}
              onChange={(e) => setScratchNotes(e.target.value)}
              placeholder="Jot down keywords or draft key points here. (Saved locally, not graded by AI)"
              rows={6}
              className="w-full p-3 border border-border bg-input/20 placeholder-muted-foreground/50 rounded-xl text-xs resize-none focus:outline-none focus:ring-1 focus:ring-primary"
            />
          </div>
        </div>
      </div>
    </div>
  )
}
