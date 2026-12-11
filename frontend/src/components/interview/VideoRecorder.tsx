import React, { useState, useEffect, useRef, useCallback } from 'react'
import {
  Video,
  Mic,
  Camera,
  Square,
  RotateCcw,
  Upload,
  AlertCircle,
  CheckCircle,
  Loader2,
  VideoOff,
  ShieldCheck
} from 'lucide-react'

interface VideoRecorderProps {
  questionId: number
  onUploadSuccess: (data: any) => void
  onCancel?: () => void
}

type RecorderState = 'initializing' | 'permission_error' | 'ready' | 'recording' | 'preview' | 'uploading'

export const VideoRecorder: React.FC<VideoRecorderProps> = ({
  questionId,
  onUploadSuccess,
  onCancel
}) => {
  const [recorderState, setRecorderState] = useState<RecorderState>('initializing')
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [recordingDuration, setRecordingDuration] = useState<number>(0)
  const [recordedBlob, setRecordedBlob] = useState<Blob | null>(null)
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [uploadProgress, setUploadProgress] = useState<string>('')
  const [consentGiven, setConsentGiven] = useState<boolean>(false)
  const [retainRecording, setRetainRecording] = useState<boolean>(true)

  const liveVideoRef = useRef<HTMLVideoElement>(null)
  const previewVideoRef = useRef<HTMLVideoElement>(null)
  const mediaStreamRef = useRef<MediaStream | null>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const recordedChunksRef = useRef<Blob[]>([])
  const timerIntervalRef = useRef<number | null>(null)

  // 1. Determine best supported MIME type
  const getSupportedMimeType = (): string => {
    const candidates = [
      'video/webm;codecs=vp8,opus',
      'video/webm;codecs=vp9,opus',
      'video/webm',
      'video/mp4;codecs=avc1,mp4a.40.2',
      'video/mp4'
    ]
    for (const type of candidates) {
      if (typeof MediaRecorder !== 'undefined' && MediaRecorder.isTypeSupported(type)) {
        return type
      }
    }
    return ''
  }

  // 2. Initialize Camera and Microphone MediaStream
  const startCamera = useCallback(async () => {
    setRecorderState('initializing')
    setErrorMessage(null)

    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        throw new Error('Your browser does not support webcam recording.')
      }

      // Request both video and audio
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: 1280 },
          height: { ideal: 720 },
          facingMode: 'user'
        },
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true
        }
      })

      mediaStreamRef.current = stream

      if (liveVideoRef.current) {
        liveVideoRef.current.srcObject = stream
      }

      setRecorderState('ready')
    } catch (err: any) {
      console.error('Camera/Mic permission error:', err)
      let msg = 'Failed to access camera and microphone.'
      if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
        msg = 'Camera or microphone permission was denied. Please allow permissions in your browser settings to continue.'
      } else if (err.name === 'NotFoundError' || err.name === 'DevicesNotFoundError') {
        msg = 'No camera or microphone device found. Please plug in a device and refresh.'
      } else if (err.name === 'NotReadableError' || err.name === 'TrackStartError') {
        msg = 'Camera is already in use by another application. Please close other video apps and retry.'
      }
      setErrorMessage(msg)
      setRecorderState('permission_error')
    }
  }, [])

  // 3. Mount camera on start, cleanup on unmount
  useEffect(() => {
    startCamera()

    return () => {
      // Cleanup all media tracks on unmount
      if (mediaStreamRef.current) {
        mediaStreamRef.current.getTracks().forEach(track => track.stop())
        mediaStreamRef.current = null
      }
      if (timerIntervalRef.current) {
        clearInterval(timerIntervalRef.current)
      }
      if (previewUrl) {
        URL.revokeObjectURL(previewUrl)
      }
    }
  }, [startCamera])

  // 4. Start Recording
  const handleStartRecording = () => {
    if (!mediaStreamRef.current) return
    if (!consentGiven) {
      setErrorMessage('Please confirm recording and analysis consent before starting.')
      return
    }

    try {
      recordedChunksRef.current = []
      const mimeType = getSupportedMimeType()
      const options: MediaRecorderOptions = mimeType ? { mimeType } : {}

      const mediaRecorder = new MediaRecorder(mediaStreamRef.current, options)
      mediaRecorderRef.current = mediaRecorder

      mediaRecorder.ondataavailable = (event: BlobEvent) => {
        if (event.data && event.data.size > 0) {
          recordedChunksRef.current.push(event.data)
        }
      }

      mediaRecorder.onstop = () => {
        const mime = mimeType || 'video/webm'
        const blob = new Blob(recordedChunksRef.current, { type: mime })
        setRecordedBlob(blob)
        const url = URL.createObjectURL(blob)
        setPreviewUrl(url)
        setRecorderState('preview')
      }

      mediaRecorder.start(1000) // 1s slice
      setRecordingDuration(0)
      setRecorderState('recording')

      // Duration counter
      timerIntervalRef.current = window.setInterval(() => {
        setRecordingDuration(prev => prev + 1)
      }, 1000)
    } catch (err: any) {
      console.error('Failed to start MediaRecorder:', err)
      setErrorMessage('Could not initialize video recording: ' + err.message)
    }
  }

  // 5. Stop Recording
  const handleStopRecording = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop()
    }
    if (timerIntervalRef.current) {
      clearInterval(timerIntervalRef.current)
      timerIntervalRef.current = null
    }
  }

  // 6. Retake Recording
  const handleRetake = () => {
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl)
      setPreviewUrl(null)
    }
    setRecordedBlob(null)
    setRecordingDuration(0)
    setRecorderState('ready')

    // Reattach stream to live preview if needed
    if (liveVideoRef.current && mediaStreamRef.current) {
      liveVideoRef.current.srcObject = mediaStreamRef.current
    }
  }

  // 7. Submit / Upload Recording to FastAPI Backend
  const handleSubmitRecording = async () => {
    if (!recordedBlob) return

    setRecorderState('uploading')
    setErrorMessage(null)
    setUploadProgress('Preparing video and audio...')

    try {
      const formData = new FormData()
      const extension = recordedBlob.type.includes('mp4') ? 'mp4' : 'webm'
      const filename = `recording_q${questionId}_${Date.now()}.${extension}`
      formData.append('file', recordedBlob, filename)
      formData.append('consent_given', String(consentGiven))
      formData.append('retain_recording', String(retainRecording))

      setUploadProgress('Uploading video stream & running audio/vision analysis...')

      // Use native fetch or axios with auth token
      const token = localStorage.getItem('token') || ''
      const response = await fetch(`/api/v1/interview/question/${questionId}/record`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`
        },
        body: formData
      })

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        throw new Error(errorData.detail || `Upload failed with status ${response.status}`)
      }

      setUploadProgress('Transcribing speech and analyzing evaluation rubrics...')
      const resultData = await response.json()
      
      // Notify parent component with feedback data
      onUploadSuccess(resultData)
    } catch (err: any) {
      console.error('Upload error:', err)
      setErrorMessage(err.message || 'Failed to upload video recording. Please try again.')
      setRecorderState('preview')
    }
  }

  // Helper formatting for MM:SS
  const formatTime = (secs: number) => {
    const m = Math.floor(secs / 60)
    const s = secs % 60
    return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`
  }

  return (
    <div className="bg-card border border-border rounded-2xl overflow-hidden shadow-md transition-all">
      {/* Video Viewport Container */}
      <div className="relative aspect-video w-full bg-slate-950 flex items-center justify-center overflow-hidden">
        {/* State: Initializing */}
        {recorderState === 'initializing' && (
          <div className="flex flex-col items-center gap-3 text-slate-200 p-6 text-center">
            <Loader2 className="w-8 h-8 animate-spin text-indigo-400" />
            <p className="text-sm font-medium text-slate-200">Accessing webcam and microphone...</p>
          </div>
        )}

        {/* State: Permission Error */}
        {recorderState === 'permission_error' && (
          <div className="flex flex-col items-center gap-3 p-6 max-w-md text-center">
            <div className="w-12 h-12 rounded-full bg-rose-500/20 text-rose-400 flex items-center justify-center">
              <VideoOff className="w-6 h-6" />
            </div>
            <h4 className="font-bold text-sm text-white">Camera Access Required</h4>
            <p className="text-xs text-slate-300 leading-relaxed">{errorMessage}</p>
            <button
              onClick={startCamera}
              className="mt-2 inline-flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground font-semibold text-xs rounded-lg hover:bg-opacity-90 transition"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>Retry Camera Permission</span>
            </button>
          </div>
        )}

        {/* State: Live Stream (Ready or Recording) */}
        {(recorderState === 'ready' || recorderState === 'recording') && (
          <div className="relative w-full h-full">
            <video
              ref={liveVideoRef}
              autoPlay
              playsInline
              muted
              className="w-full h-full object-cover scale-x-[-1]" // mirrored
            />

            {/* Recording Status Overlay */}
            {recorderState === 'recording' && (
              <div className="absolute top-4 left-4 flex items-center gap-2 px-3 py-1.5 bg-slate-900/80 backdrop-blur-md rounded-full border border-rose-500/30 text-rose-400 text-xs font-bold">
                <span className="w-2.5 h-2.5 rounded-full bg-rose-500 animate-pulse" />
                <span>REC {formatTime(recordingDuration)}</span>
              </div>
            )}

            {recorderState === 'ready' && (
              <div className="absolute top-4 left-4 flex items-center gap-2 px-3 py-1 bg-slate-900/70 backdrop-blur-md rounded-full text-slate-300 text-xs">
                <Camera className="w-3.5 h-3.5 text-emerald-400" />
                <span>Camera Ready</span>
              </div>
            )}
          </div>
        )}

        {/* State: Preview of Recorded Video */}
        {recorderState === 'preview' && previewUrl && (
          <div className="relative w-full h-full bg-black">
            <video
              ref={previewVideoRef}
              src={previewUrl}
              controls
              playsInline
              className="w-full h-full object-contain"
            />
            <div className="absolute top-4 left-4 flex items-center gap-1.5 px-3 py-1 bg-slate-900/80 backdrop-blur-md rounded-full text-slate-300 text-xs font-medium">
              <CheckCircle className="w-3.5 h-3.5 text-emerald-400" />
              <span>Recording Duration: {formatTime(recordingDuration)}</span>
            </div>
          </div>
        )}

        {/* State: Uploading / Processing */}
        {recorderState === 'uploading' && (
          <div className="flex flex-col items-center gap-3 p-8 text-center max-w-sm">
            <div className="relative w-14 h-14">
              <div className="absolute inset-0 rounded-full border-4 border-indigo-400/25 animate-pulse" />
              <div className="w-14 h-14 rounded-full border-4 border-indigo-400 border-t-transparent animate-spin flex items-center justify-center">
                <Upload className="w-6 h-6 text-indigo-400" />
              </div>
            </div>
            <h4 className="font-bold text-sm text-white">Processing Video Response</h4>
            <p className="text-xs text-slate-300">{uploadProgress}</p>
          </div>
        )}
      </div>

      {/* Privacy Consent & Retention Controls */}
      <div className="px-4 sm:px-5 py-3 bg-muted/50 border-t border-border space-y-2">
        <label className="flex items-start gap-2.5 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={consentGiven}
            onChange={(e) => {
              setConsentGiven(e.target.checked)
              if (e.target.checked) setErrorMessage(null)
            }}
            className="mt-0.5 h-4 w-4 rounded border-border text-primary focus:ring-primary"
          />
          <span className="text-xs text-foreground leading-relaxed">
            <strong className="inline-flex items-center gap-1 text-primary">
              <ShieldCheck className="w-3.5 h-3.5" /> Recording Consent:
            </strong>{' '}
            I consent to webcam &amp; microphone recording and automated analysis of speech delivery, framing, and posture for my private feedback report.
          </span>
        </label>

        <label className="flex items-center gap-2.5 cursor-pointer select-none pl-6">
          <input
            type="checkbox"
            checked={retainRecording}
            onChange={(e) => setRetainRecording(e.target.checked)}
            className="h-3.5 w-3.5 rounded border-border text-primary focus:ring-primary"
          />
          <span className="text-[11px] text-muted-foreground">
            Keep encrypted video playback stored in my history (uncheck to analyze only and immediately erase raw media files)
          </span>
        </label>
      </div>

      {/* Control Bar & Action Buttons */}
      <div className="p-4 sm:p-5 bg-card border-t border-border flex flex-col sm:flex-row items-center justify-between gap-3">
        {/* Device Indicators */}
        <div className="flex items-center gap-3 text-xs text-muted-foreground">
          <span className="flex items-center gap-1">
            <Video className="w-3.5 h-3.5 text-primary" />
            <span>HD Video</span>
          </span>
          <span className="flex items-center gap-1">
            <Mic className="w-3.5 h-3.5 text-primary" />
            <span>HQ Audio</span>
          </span>
        </div>

        {/* Actions based on state */}
        <div className="flex items-center gap-2.5">
          {onCancel && (
            <button
              type="button"
              onClick={onCancel}
              className="px-3 py-1.5 text-xs font-semibold text-muted-foreground hover:text-foreground transition"
            >
              Cancel
            </button>
          )}

          {recorderState === 'ready' && (
            <button
              type="button"
              onClick={handleStartRecording}
              disabled={!consentGiven}
              title={!consentGiven ? 'Please confirm recording consent above first' : 'Start Recording'}
              className="inline-flex items-center gap-2 px-5 py-2.5 bg-rose-600 hover:bg-rose-700 text-white font-bold text-xs rounded-xl transition shadow-md shadow-rose-600/20 disabled:opacity-45 disabled:cursor-not-allowed"
            >
              <span className="w-2.5 h-2.5 rounded-full bg-white animate-pulse" />
              <span>Start Recording</span>
            </button>
          )}

          {recorderState === 'recording' && (
            <button
              onClick={handleStopRecording}
              className="inline-flex items-center gap-2 px-5 py-2.5 bg-slate-800 hover:bg-slate-700 text-white font-bold text-xs rounded-xl transition border border-rose-500/50 shadow-md"
            >
              <Square className="w-3.5 h-3.5 text-rose-400 fill-rose-400" />
              <span>Stop Recording ({formatTime(recordingDuration)})</span>
            </button>
          )}

          {recorderState === 'preview' && (
            <>
              <button
                onClick={handleRetake}
                className="inline-flex items-center gap-1.5 px-4 py-2 border border-border bg-muted/40 hover:bg-muted text-foreground text-xs font-semibold rounded-xl transition"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span>Retake</span>
              </button>

              <button
                onClick={handleSubmitRecording}
                className="inline-flex items-center gap-2 px-6 py-2 bg-primary hover:bg-opacity-95 text-primary-foreground text-xs font-bold rounded-xl transition shadow-md shadow-primary/20"
              >
                <Upload className="w-3.5 h-3.5" />
                <span>Submit Video Answer</span>
              </button>
            </>
          )}
        </div>
      </div>

      {/* Error notification banner */}
      {errorMessage && recorderState !== 'permission_error' && (
        <div className="p-3 bg-rose-500/10 border-t border-rose-500/20 text-rose-500 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}
    </div>
  )
}

export default VideoRecorder
