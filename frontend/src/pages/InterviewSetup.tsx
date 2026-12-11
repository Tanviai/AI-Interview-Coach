import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Sparkles, Briefcase, Building, ShieldAlert, Award, Clock, User, ArrowRight } from 'lucide-react'
import api from '../services/api'

const ROLES = ["AI Engineer", "Software Engineer", "Frontend Developer", "Backend Developer", "Data Scientist", "ML Engineer", "Product Manager"]
const COMPANIES = ["Google", "Amazon", "Microsoft", "Meta", "Apple", "Netflix", "Adobe", "Accenture", "TCS", "Infosys", "Deloitte", "Startup"]
const TYPES = ["Technical", "Behavioral", "HR", "Coding & DSA", "Mixed"]
const DIFFICULTIES = ["Easy", "Medium", "Hard"]
const EXPERIENCE_LEVELS = ["Fresher", "Junior", "Mid-level", "Senior"]
const DURATIONS = [
  { val: 15, label: "15 Minutes (3 Questions)" },
  { val: 30, label: "30 Minutes (5 Questions)" },
  { val: 45, label: "45 Minutes (7 Questions)" },
  { val: 60, label: "60 Minutes (9 Questions)" }
]
const PERSONAS = [
  { val: "Friendly Mentor", desc: "Encouraging, supportive, and provides guiding hints." },
  { val: "Standard HR", desc: "Structured, neutral, evaluating core alignment." },
  { val: "FAANG Senior Engineer", desc: "Rigorous, deep architectural follow-up questions." },
  { val: "Startup Founder", desc: "Fast-paced, product execution and project focused." }
]

export default function InterviewSetup() {
  const navigate = useNavigate()
  const [role, setRole] = useState(ROLES[0])
  const [company, setCompany] = useState(COMPANIES[0])
  const [type, setType] = useState(TYPES[0])
  const [difficulty, setDifficulty] = useState(DIFFICULTIES[1])
  const [experienceLevel, setExperienceLevel] = useState(EXPERIENCE_LEVELS[2])
  const [duration, setDuration] = useState(DURATIONS[0].val)
  const [persona, setPersona] = useState(PERSONAS[0].val)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleStart = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError(null)

    try {
      const response = await api.post('/interview/start', {
        role,
        company,
        difficulty,
        experience_level: experienceLevel,
        interview_type: type,
        persona,
        duration
      })
      
      const { session_id, first_question, question_id, question_audio_url, total_questions } = response.data
      
      // Navigate to the interview room, passing the state
      navigate(`/interview/room/${session_id}`, {
        state: {
          firstQuestion: first_question,
          firstQuestionAudioUrl: question_audio_url,
          questionId: question_id,
          totalQuestions: total_questions,
          role,
          company,
          difficulty,
          experienceLevel,
          persona,
          duration
        }
      })
    } catch (err: any) {
      setError(err.response?.data?.detail || "Failed to start interview. Make sure the backend is active.")
      setLoading(false)
    }
  }

  return (
    <div className="max-w-4xl mx-auto space-y-8 py-6">
      <div className="text-center space-y-2">
        <h1 className="text-3xl font-extrabold tracking-tight">Setup your Interview</h1>
        <p className="text-muted-foreground text-sm sm:text-base max-w-lg mx-auto">
          Tailor your AI interviewer persona, difficulty, company, and role settings to simulate a real-world interview.
        </p>
      </div>

      {error && (
        <div className="p-4 bg-destructive/10 border border-destructive/20 text-destructive text-sm rounded-lg flex items-center gap-3">
          <ShieldAlert size={18} />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleStart} className="grid grid-cols-1 md:grid-cols-2 gap-6 bg-card border border-border p-6 sm:p-8 rounded-2xl shadow-xl glass-card">
        {/* Role */}
        <div className="space-y-2">
          <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
            <Briefcase size={14} />
            <span>Job Role</span>
          </label>
          <select 
            value={role} 
            onChange={(e) => setRole(e.target.value)}
            className="w-full p-3 border border-border bg-input/40 rounded-lg text-sm focus:ring-2 focus:ring-primary focus:outline-none transition"
          >
            {ROLES.map((r, idx) => <option key={idx} value={r} className="bg-card">{r}</option>)}
          </select>
        </div>

        {/* Company */}
        <div className="space-y-2">
          <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
            <Building size={14} />
            <span>Target Company</span>
          </label>
          <select 
            value={company} 
            onChange={(e) => setCompany(e.target.value)}
            className="w-full p-3 border border-border bg-input/40 rounded-lg text-sm focus:ring-2 focus:ring-primary focus:outline-none transition"
          >
            {COMPANIES.map((c, idx) => <option key={idx} value={c} className="bg-card">{c}</option>)}
          </select>
        </div>

        {/* Type */}
        <div className="space-y-2">
          <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
            <Award size={14} />
            <span>Interview Type</span>
          </label>
          <select 
            value={type} 
            onChange={(e) => setType(e.target.value)}
            className="w-full p-3 border border-border bg-input/40 rounded-lg text-sm focus:ring-2 focus:ring-primary focus:outline-none transition"
          >
            {TYPES.map((t, idx) => <option key={idx} value={t} className="bg-card">{t}</option>)}
          </select>
        </div>

        {/* Difficulty */}
        <div className="space-y-2">
          <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
            <Sparkles size={14} />
            <span>Difficulty Level</span>
          </label>
          <select 
            value={difficulty} 
            onChange={(e) => setDifficulty(e.target.value)}
            className="w-full p-3 border border-border bg-input/40 rounded-lg text-sm focus:ring-2 focus:ring-primary focus:outline-none transition"
          >
            {DIFFICULTIES.map((d, idx) => <option key={idx} value={d} className="bg-card">{d}</option>)}
          </select>
        </div>

        {/* Experience Level */}
        <div className="space-y-2">
          <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
            <User size={14} />
            <span>Experience Level</span>
          </label>
          <select 
            value={experienceLevel} 
            onChange={(e) => setExperienceLevel(e.target.value)}
            className="w-full p-3 border border-border bg-input/40 rounded-lg text-sm focus:ring-2 focus:ring-primary focus:outline-none transition"
          >
            {EXPERIENCE_LEVELS.map((exp, idx) => <option key={idx} value={exp} className="bg-card">{exp}</option>)}
          </select>
        </div>

        {/* Duration */}
        <div className="space-y-2 md:col-span-2">
          <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
            <Clock size={14} />
            <span>Interview Duration</span>
          </label>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {DURATIONS.map((dur) => (
              <button
                key={dur.val}
                type="button"
                onClick={() => setDuration(dur.val)}
                className={`p-3.5 border rounded-xl text-xs font-semibold text-center transition flex flex-col justify-center items-center ${
                  duration === dur.val 
                    ? 'border-primary bg-primary/10 text-primary shadow-sm' 
                    : 'border-border bg-card/20 hover:border-primary/40'
                }`}
              >
                <span>{dur.label}</span>
              </button>
            ))}
          </div>
        </div>

        {/* Persona */}
        <div className="space-y-2 md:col-span-2">
          <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
            <User size={14} />
            <span>Interviewer Persona</span>
          </label>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {PERSONAS.map((pers) => (
              <button
                key={pers.val}
                type="button"
                onClick={() => setPersona(pers.val)}
                className={`p-4 border rounded-xl text-left transition flex flex-col space-y-1.5 ${
                  persona === pers.val 
                    ? 'border-primary bg-primary/10 text-primary shadow-sm' 
                    : 'border-border bg-card/20 hover:border-primary/40'
                }`}
              >
                <span className="font-bold text-sm">{pers.val}</span>
                <span className="text-xs text-muted-foreground leading-normal">{pers.desc}</span>
              </button>
            ))}
          </div>
        </div>

        {/* Start Button */}
        <div className="md:col-span-2 pt-4 flex justify-end">
          <button
            type="submit"
            disabled={loading}
            className="w-full sm:w-auto inline-flex items-center justify-center gap-2.5 px-6 py-3 bg-primary text-primary-foreground font-bold rounded-lg text-sm hover:bg-opacity-95 transition shadow-lg shadow-primary/25 disabled:opacity-50"
          >
            {loading ? (
              <div className="w-5 h-5 border-2 border-primary-foreground border-t-transparent rounded-full animate-spin"></div>
            ) : (
              <>
                <span>Start Mock Session</span>
                <ArrowRight size={16} />
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  )
}
