import React, { useState } from 'react'
import { FileText, Sparkles, RefreshCw, BarChart2, CheckSquare, Layers } from 'lucide-react'
import { useResume } from '../hooks/useResume'
import ResumeUploader from '../components/resume/ResumeUploader'
import ATSScore from '../components/resume/ATSScore'
import ResumeSections from '../components/resume/ResumeSections'
import JobMatch from '../components/resume/JobMatch'

export default function Resume() {
  const { data: resume, isLoading, isError, refetch } = useResume()
  const [activeTab, setActiveTab] = useState<'ats' | 'parsed' | 'job'>('ats')
  const [showReuploader, setShowReuploader] = useState(false)

  if (isLoading) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center">
        <div className="flex flex-col items-center space-y-4">
          <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin"></div>
          <p className="text-sm font-medium text-muted-foreground">Retrieving resume data...</p>
        </div>
      </div>
    )
  }

  // Render Uploader if no resume exists yet
  if (isError || !resume) {
    return (
      <div className="space-y-6 sm:space-y-8 max-w-4xl mx-auto py-8">
        <div className="text-center space-y-2">
          <h1 className="text-3xl font-extrabold tracking-tight">Resume Parser & ATS Analyzer</h1>
          <p className="text-muted-foreground max-w-md mx-auto text-sm sm:text-base">
            Upload your resume in PDF format to get an instant AI-powered ATS score, parsed summary details, and tailored job alignment matchers.
          </p>
        </div>
        
        <div className="p-6 bg-card rounded-xl border border-border shadow-sm">
          <ResumeUploader />
        </div>
      </div>
    )
  }

  const formattedDate = new Date(resume.created_at).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric'
  })

  const formattedSize = (resume.file_size / (1024 * 1024)).toFixed(2)

  return (
    <div className="space-y-6 sm:space-y-8 max-w-6xl mx-auto">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-border pb-6">
        <div className="space-y-1">
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">Resume Center</h1>
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5 text-xs text-muted-foreground">
            <span className="flex items-center gap-1">
              <FileText size={14} />
              <span className="font-semibold">{resume.filename}</span>
            </span>
            <span>•</span>
            <span>Size: {formattedSize} MB</span>
            <span>•</span>
            <span>Uploaded: {formattedDate}</span>
          </div>
        </div>

        <button
          onClick={() => setShowReuploader(!showReuploader)}
          className="inline-flex items-center justify-center gap-2 px-4 py-2 border border-border bg-card hover:bg-muted text-sm font-semibold rounded-lg transition"
        >
          <RefreshCw size={14} className={showReuploader ? 'rotate-45 transition-all' : ''} />
          <span>{showReuploader ? 'Cancel' : 'Upload New Resume'}</span>
        </button>
      </div>

      {/* Accordion Upload Area */}
      {showReuploader && (
        <div className="p-6 bg-card rounded-xl border border-border shadow-sm animate-slide-down">
          <h3 className="font-bold text-sm mb-4">Replace Current Resume</h3>
          <ResumeUploader />
        </div>
      )}

      {/* Tab Selectors */}
      <div className="flex border-b border-border space-x-2">
        <button
          onClick={() => setActiveTab('ats')}
          className={`flex items-center gap-2 px-4 py-2.5 text-sm font-semibold border-b-2 transition -mb-px ${
            activeTab === 'ats' 
              ? 'border-primary text-primary' 
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
        >
          <BarChart2 size={16} />
          <span>ATS Evaluation</span>
        </button>
        <button
          onClick={() => setActiveTab('parsed')}
          className={`flex items-center gap-2 px-4 py-2.5 text-sm font-semibold border-b-2 transition -mb-px ${
            activeTab === 'parsed' 
              ? 'border-primary text-primary' 
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
        >
          <Layers size={16} />
          <span>Parsed Sections</span>
        </button>
        <button
          onClick={() => setActiveTab('job')}
          className={`flex items-center gap-2 px-4 py-2.5 text-sm font-semibold border-b-2 transition -mb-px ${
            activeTab === 'job' 
              ? 'border-primary text-primary' 
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
        >
          <CheckSquare size={16} />
          <span>Job Description Match</span>
        </button>
      </div>

      {/* Tab Panels */}
      <div className="space-y-6">
        {activeTab === 'ats' && resume.ats_analysis && (
          <ATSScore analysis={resume.ats_analysis} />
        )}

        {activeTab === 'parsed' && resume.parsed_data && (
          <ResumeSections data={resume.parsed_data} />
        )}

        {activeTab === 'job' && (
          <JobMatch />
        )}
      </div>
    </div>
  )
}
