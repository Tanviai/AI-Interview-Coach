import React, { useState, useEffect, useRef } from 'react'
import {
  Volume2,
  VolumeX,
  RotateCcw,
  Bot,
  HelpCircle,
  CornerDownRight
} from 'lucide-react'

interface VoiceInterviewerProps {
  questionNumber: number
  questionText: string
  audioUrl?: string | null
  persona?: string
  isFollowUp?: boolean
  followUpContext?: string | null
  autoPlay?: boolean
}

export const VoiceInterviewer: React.FC<VoiceInterviewerProps> = ({
  questionNumber,
  questionText,
  audioUrl,
  persona = 'Friendly Mentor',
  isFollowUp = false,
  followUpContext,
  autoPlay = true
}) => {
  const [isPlaying, setIsPlaying] = useState<boolean>(false)
  const [isMuted, setIsMuted] = useState<boolean>(false)
  const [hasPlayedOnce, setHasPlayedOnce] = useState<boolean>(false)
  const audioRef = useRef<HTMLAudioElement | null>(null)

  // 1. Handle Audio Playback
  useEffect(() => {
    // Reset play status when question text or audioUrl changes
    setHasPlayedOnce(false)
    setIsPlaying(false)

    if (audioRef.current) {
      audioRef.current.pause()
      audioRef.current.currentTime = 0
    }

    if (!isMuted && autoPlay) {
      playAudio()
    }
  }, [questionText, audioUrl])

  const playAudio = () => {
    if (isMuted) return

    if (audioUrl) {
      if (!audioRef.current) {
        audioRef.current = new Audio(audioUrl)
      } else {
        audioRef.current.src = audioUrl
      }

      audioRef.current.onplay = () => setIsPlaying(true)
      audioRef.current.onended = () => {
        setIsPlaying(false)
        setHasPlayedOnce(true)
      }
      audioRef.current.onerror = () => {
        console.warn('Audio playback error, falling back to Web Speech API')
        fallbackWebSpeech()
      }

      audioRef.current.play().catch(err => {
        console.warn('Autoplay prevented by browser policy, user can click Replay:', err)
        setIsPlaying(false)
      })
    } else {
      fallbackWebSpeech()
    }
  }

  const fallbackWebSpeech = () => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel()
      const utterance = new SpeechSynthesisUtterance(questionText)
      utterance.rate = 0.95
      utterance.pitch = 1.0
      utterance.onstart = () => setIsPlaying(true)
      utterance.onend = () => {
        setIsPlaying(false)
        setHasPlayedOnce(true)
      }
      utterance.onerror = () => setIsPlaying(false)
      window.speechSynthesis.speak(utterance)
    }
  }

  const handleReplay = () => {
    if (audioRef.current) {
      audioRef.current.currentTime = 0
    }
    playAudio()
  }

  const toggleMute = () => {
    setIsMuted(prev => {
      const nextMuted = !prev
      if (nextMuted) {
        if (audioRef.current) {
          audioRef.current.pause()
        }
        if ('speechSynthesis' in window) {
          window.speechSynthesis.cancel()
        }
        setIsPlaying(false)
      } else {
        playAudio()
      }
      return nextMuted
    })
  }

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (audioRef.current) {
        audioRef.current.pause()
        audioRef.current = null
      }
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel()
      }
    }
  }, [])

  return (
    <div className="bg-card border border-border rounded-2xl p-5 sm:p-6 shadow-sm space-y-4 transition-all">
      {/* Top Banner: Interviewer Identity & Audio Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          {/* Avatar with speaking wave rings */}
          <div className="relative">
            <div className={`w-11 h-11 rounded-2xl flex items-center justify-center font-bold text-sm shadow-md transition-all ${
              isPlaying
                ? 'bg-primary text-primary-foreground ring-4 ring-primary/20 scale-105'
                : 'bg-muted/70 text-foreground border border-border'
            }`}>
              <Bot className="w-5 h-5" />
            </div>
            {isPlaying && (
              <span className="absolute -top-1 -right-1 flex h-3 w-3">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
                <span className="relative inline-flex rounded-full h-3 w-3 bg-emerald-500" />
              </span>
            )}
          </div>

          <div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold text-foreground">AI Interviewer</span>
              <span className="px-2 py-0.5 bg-primary/10 text-primary border border-primary/20 rounded-md text-[10px] font-bold">
                {persona}
              </span>
            </div>
            <div className="flex items-center gap-2 mt-0.5">
              <span className="text-[11px] text-muted-foreground font-medium">
                {isPlaying ? (
                  <span className="text-emerald-500 font-semibold flex items-center gap-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
                    Speaking question...
                  </span>
                ) : hasPlayedOnce ? (
                  'Finished speaking'
                ) : (
                  'Voice ready'
                )}
              </span>
            </div>
          </div>
        </div>

        {/* Audio Controls: Mute/Unmute & Replay */}
        <div className="flex items-center gap-2">
          {/* Audio Visualizer Waves (when playing) */}
          {isPlaying && (
            <div className="flex items-center gap-0.5 px-2.5 py-1.5 bg-primary/5 rounded-lg border border-primary/10">
              <div className="w-1 h-3 bg-primary animate-pulse rounded-full" />
              <div className="w-1 h-5 bg-primary animate-pulse delay-75 rounded-full" />
              <div className="w-1 h-2 bg-primary animate-pulse delay-150 rounded-full" />
              <div className="w-1 h-4 bg-primary animate-pulse delay-100 rounded-full" />
            </div>
          )}

          <button
            type="button"
            onClick={toggleMute}
            className={`p-2 rounded-xl border text-xs font-semibold transition ${
              isMuted
                ? 'bg-rose-500/10 text-rose-500 border-rose-500/20'
                : 'bg-muted/30 hover:bg-muted text-foreground border-border'
            }`}
            title={isMuted ? 'Unmute AI Voice' : 'Mute AI Voice'}
          >
            {isMuted ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
          </button>

          <button
            type="button"
            onClick={handleReplay}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-muted/40 hover:bg-muted text-foreground border border-border rounded-xl text-xs font-semibold transition"
            title="Replay Spoken Question"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Replay Voice</span>
          </button>
        </div>
      </div>

      {/* Follow-up Question Indicator Banner */}
      {isFollowUp && (
        <div className="flex items-center gap-2 px-3 py-2 bg-amber-500/10 border border-amber-500/20 rounded-xl text-xs text-amber-500 font-semibold animate-fade-in">
          <CornerDownRight className="w-4 h-4 flex-shrink-0" />
          <span>Follow-up Question: {followUpContext || 'Digging deeper into your previous answer'}</span>
        </div>
      )}

      {/* Spoken Question Prompt Display */}
      <div className="p-4 sm:p-5 bg-muted/15 border border-border rounded-xl space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-bold text-primary uppercase tracking-wider flex items-center gap-1.5">
            <HelpCircle className="w-3.5 h-3.5" />
            <span>Question #{questionNumber}</span>
          </span>
          <span className="text-[11px] text-muted-foreground">Listen & prepare your response</span>
        </div>
        <h2 className="text-base sm:text-lg font-bold text-foreground leading-relaxed">
          {questionText}
        </h2>
      </div>
    </div>
  )
}

export default VoiceInterviewer
