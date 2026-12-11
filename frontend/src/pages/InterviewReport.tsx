import { useState, useEffect } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { AlertCircle } from 'lucide-react'
import api from '../services/api'
import FeedbackDashboard, { FullReportData } from '../components/interview/FeedbackDashboard'

export default function InterviewReport() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()

  const [report, setReport] = useState<FullReportData | null>(null)
  const [loading, setLoading] = useState(true)
  const [downloadingPdf, setDownloadingPdf] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchReport = async () => {
    setLoading(true)
    setError(null)
    try {
      const response = await api.get(`/interview/report/${id}`)
      setReport(response.data)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not retrieve completed interview report.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchReport()
  }, [id])

  const handleDownloadPdf = async () => {
    if (!report) return
    setDownloadingPdf(true)
    try {
      const response = await api.get(`/interview/report/${report.session_id}/pdf`, {
        responseType: 'blob'
      })
      const blob = new Blob([response.data], { type: 'application/pdf' })
      const downloadUrl = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = downloadUrl
      link.download = `interview_report_${report.session_id}.pdf`
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(downloadUrl)
    } catch {
      alert('Failed to generate PDF. Make sure the backend reportlab service is running.')
    } finally {
      setDownloadingPdf(false)
    }
  }

  const handleDeleteQuestionRecording = async (questionId: number) => {
    if (!window.confirm('Permanently delete this question recording file? Transcript and scores remain available.')) {
      return
    }
    try {
      await api.delete(`/interview/question/${questionId}/recording`)
      setReport(prev => {
        if (!prev) return prev
        return {
          ...prev,
          questions: prev.questions.map(q =>
            q.id === questionId ? { ...q, video_url: null, audio_url: null } : q
          )
        }
      })
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to delete recording.')
    }
  }

  const handleDeleteSession = async () => {
    if (!report) return
    if (
      !window.confirm(
        'Permanently delete this entire interview session, report, and all associated video/audio recordings? This action cannot be undone.'
      )
    ) {
      return
    }
    try {
      await api.delete(`/interview/session/${report.session_id}`)
      navigate('/interview/history')
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to delete interview session.')
    }
  }

  if (loading) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center">
        <div className="flex flex-col items-center space-y-4">
          <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin"></div>
          <p className="text-sm font-medium text-muted-foreground">Compiling performance assessment report...</p>
        </div>
      </div>
    )
  }

  if (error || !report) {
    return (
      <div className="max-w-2xl mx-auto text-center space-y-4 py-12">
        <div className="p-4 bg-destructive/10 border border-destructive/20 text-destructive rounded-xl inline-flex items-center gap-2">
          <AlertCircle size={20} />
          <span>{error || 'Report not found.'}</span>
        </div>
        <div>
          <Link
            to="/"
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-primary text-primary-foreground font-semibold rounded-lg text-sm hover:bg-opacity-90 transition"
          >
            Go to Dashboard
          </Link>
        </div>
      </div>
    )
  }

  return (
    <FeedbackDashboard
      report={report}
      downloadingPdf={downloadingPdf}
      onDownloadPdf={handleDownloadPdf}
      onDeleteQuestionRecording={handleDeleteQuestionRecording}
      onDeleteSession={handleDeleteSession}
    />
  )
}
