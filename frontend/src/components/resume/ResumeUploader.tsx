import React, { useState, useRef } from 'react'
import { UploadCloud, FileText, AlertCircle, Sparkles } from 'lucide-react'
import { useUploadResume } from '../../hooks/useResume'

export default function ResumeUploader() {
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [dragActive, setDragActive] = useState(false)
  const [localError, setLocalError] = useState<string | null>(null)
  const uploadMutation = useUploadResume()

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true)
    } else if (e.type === "dragleave") {
      setDragActive(false)
    }
  }

  const validateAndUpload = (file: File) => {
    setLocalError(null)
    
    if (file.type !== 'application/pdf') {
      setLocalError('Only PDF format is accepted.')
      return
    }

    if (file.size > 5 * 1024 * 1024) {
      setLocalError('File size exceeds the 5MB limit.')
      return
    }

    uploadMutation.mutate(file)
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      validateAndUpload(e.dataTransfer.files[0])
    }
  }

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    e.preventDefault()
    if (e.target.files && e.target.files[0]) {
      validateAndUpload(e.target.files[0])
    }
  }

  const onButtonClick = () => {
    fileInputRef.current?.click()
  }

  const error = localError || uploadMutation.error?.message

  return (
    <div className="w-full">
      <div 
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        className={`relative border-2 border-dashed rounded-2xl p-8 sm:p-12 text-center transition flex flex-col items-center justify-center min-h-[300px] bg-card/30 backdrop-blur-xs ${
          dragActive 
            ? 'border-primary bg-primary/5 scale-[1.01]' 
            : 'border-border hover:border-primary/55'
        }`}
      >
        <input 
          ref={fileInputRef}
          type="file" 
          className="hidden" 
          accept=".pdf"
          onChange={handleChange}
        />

        {uploadMutation.isPending ? (
          <div className="flex flex-col items-center space-y-4">
            <div className="relative">
              <div className="w-16 h-16 border-4 border-primary border-t-transparent rounded-full animate-spin"></div>
              <Sparkles className="absolute inset-0 m-auto text-primary animate-pulse" size={24} />
            </div>
            <div>
              <h3 className="text-lg font-bold">Parsing Resume...</h3>
              <p className="text-sm text-muted-foreground mt-1 max-w-xs">
                Extracting text, identifying sections, and analyzing ATS score. This might take a few seconds.
              </p>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="mx-auto w-16 h-16 rounded-2xl bg-primary/10 text-primary flex items-center justify-center shadow-inner">
              <UploadCloud size={32} />
            </div>
            
            <div>
              <h3 className="text-xl font-bold">Upload your resume</h3>
              <p className="text-sm text-muted-foreground mt-1.5 max-w-sm">
                Drag and drop your resume here, or click to browse. Supported format: PDF (Max 5MB).
              </p>
            </div>

            <button 
              type="button"
              onClick={onButtonClick}
              className="inline-flex items-center gap-2 px-5 py-2.5 bg-primary text-primary-foreground font-semibold rounded-lg text-sm hover:bg-opacity-90 transition shadow-lg shadow-primary/15"
            >
              Browse Files
            </button>
          </div>
        )}
      </div>

      {error && (
        <div className="mt-4 p-4 rounded-lg bg-destructive/10 border border-destructive/20 text-destructive text-sm flex items-center gap-3 animate-headshake">
          <AlertCircle size={18} className="flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}
    </div>
  )
}
