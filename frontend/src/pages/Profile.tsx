import React, { useState, useEffect } from 'react'
import { User, GraduationCap, Briefcase, Globe, Save, CheckCircle, AlertCircle, Sparkles } from 'lucide-react'
import api from '../services/api'

interface ProfileData {
  id: number
  email: string
  name: string
  first_name?: string
  last_name?: string
  college?: string
  branch?: string
  graduation_year?: string
  target_company?: string
  target_role?: string
  skills?: string
  github?: string
  linkedin?: string
  bio?: string
  streak_count: number
  resume_score?: number
}

export default function Profile() {
  const [profile, setProfile] = useState<ProfileData | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [savedSuccess, setSavedSuccess] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Form states
  const [name, setName] = useState('')
  const [college, setCollege] = useState('')
  const [branch, setBranch] = useState('')
  const [graduationYear, setGraduationYear] = useState('')
  const [targetCompany, setTargetCompany] = useState('')
  const [targetRole, setTargetRole] = useState('')
  const [skills, setSkills] = useState('')
  const [github, setGithub] = useState('')
  const [linkedin, setLinkedin] = useState('')
  const [bio, setBio] = useState('')

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const response = await api.get('/profile')
        const p = response.data
        setProfile(p)
        setName(p.name || '')
        setCollege(p.college || '')
        setBranch(p.branch || '')
        setGraduationYear(p.graduation_year || '')
        setTargetCompany(p.target_company || '')
        setTargetRole(p.target_role || '')
        setSkills(p.skills || '')
        setGithub(p.github || '')
        setLinkedin(p.linkedin || '')
        setBio(p.bio || '')
      } catch (err: any) {
        setError(err.response?.data?.detail || "Failed to load profile details.")
      } finally {
        setLoading(false)
      }
    }
    fetchProfile()
  }, [])

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setError(null)
    setSavedSuccess(false)

    try {
      const response = await api.put('/profile', {
        name,
        college,
        branch,
        graduation_year: graduationYear,
        target_company: targetCompany,
        target_role: targetRole,
        skills,
        github,
        linkedin,
        bio
      })
      setProfile(response.data)
      setSavedSuccess(true)
      setTimeout(() => setSavedSuccess(false), 4000)
    } catch (err: any) {
      setError(err.response?.data?.detail || "Failed to update profile.")
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center">
        <div className="flex flex-col items-center space-y-4">
          <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin"></div>
          <p className="text-sm font-medium text-muted-foreground">Loading profile data...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-4xl mx-auto space-y-8 py-6">
      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-border pb-6">
        <div className="space-y-1">
          <h1 className="text-3xl font-extrabold tracking-tight">Candidate Profile</h1>
          <p className="text-xs text-muted-foreground">
            Manage your academic credentials, target companies, and personal links for customized interviews.
          </p>
        </div>

        {/* Stats Pills */}
        <div className="flex items-center gap-3">
          <div className="px-3.5 py-1.5 bg-primary/10 border border-primary/20 rounded-xl text-xs font-bold text-primary flex items-center gap-1.5">
            <Sparkles size={14} />
            <span>Streak: {profile?.streak_count || 0} Days</span>
          </div>
          {profile?.resume_score && (
            <div className="px-3.5 py-1.5 bg-emerald-500/10 border border-emerald-500/20 rounded-xl text-xs font-bold text-emerald-500">
              ATS Score: {profile.resume_score}/100
            </div>
          )}
        </div>
      </div>

      {savedSuccess && (
        <div className="p-4 bg-emerald-500/10 border border-emerald-500/20 text-emerald-500 text-xs font-semibold rounded-xl flex items-center gap-2">
          <CheckCircle size={16} />
          <span>Profile updated successfully in MySQL!</span>
        </div>
      )}

      {error && (
        <div className="p-4 bg-destructive/10 border border-destructive/20 text-destructive text-xs font-semibold rounded-xl flex items-center gap-2">
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleSave} className="bg-card border border-border p-6 sm:p-8 rounded-2xl shadow-sm space-y-6">
        {/* Personal Details */}
        <div className="space-y-4">
          <h3 className="text-sm font-bold uppercase tracking-wider text-primary border-b border-border pb-2 flex items-center gap-2">
            <User size={16} />
            <span>Personal Information</span>
          </h3>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="text-xs font-bold text-muted-foreground">Full Name</label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. Alex Johnson"
                className="w-full p-3 bg-input/30 border border-border rounded-lg text-sm focus:outline-none focus:ring-1 focus:ring-primary"
                required
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-bold text-muted-foreground">Email Address (Read-only)</label>
              <input
                type="email"
                value={profile?.email || ''}
                disabled
                className="w-full p-3 bg-muted/40 border border-border rounded-lg text-sm text-muted-foreground cursor-not-allowed"
              />
            </div>
          </div>
        </div>

        {/* Academic Details */}
        <div className="space-y-4">
          <h3 className="text-sm font-bold uppercase tracking-wider text-primary border-b border-border pb-2 flex items-center gap-2">
            <GraduationCap size={16} />
            <span>Academic Background</span>
          </h3>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="space-y-1.5 sm:col-span-1">
              <label className="text-xs font-bold text-muted-foreground">College / University</label>
              <input
                type="text"
                value={college}
                onChange={(e) => setCollege(e.target.value)}
                placeholder="e.g. Stanford University"
                className="w-full p-3 bg-input/30 border border-border rounded-lg text-sm focus:outline-none focus:ring-1 focus:ring-primary"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-bold text-muted-foreground">Branch / Major</label>
              <input
                type="text"
                value={branch}
                onChange={(e) => setBranch(e.target.value)}
                placeholder="e.g. Computer Science"
                className="w-full p-3 bg-input/30 border border-border rounded-lg text-sm focus:outline-none focus:ring-1 focus:ring-primary"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-bold text-muted-foreground">Graduation Year</label>
              <input
                type="text"
                value={graduationYear}
                onChange={(e) => setGraduationYear(e.target.value)}
                placeholder="e.g. 2025"
                className="w-full p-3 bg-input/30 border border-border rounded-lg text-sm focus:outline-none focus:ring-1 focus:ring-primary"
              />
            </div>
          </div>
        </div>

        {/* Career Targets */}
        <div className="space-y-4">
          <h3 className="text-sm font-bold uppercase tracking-wider text-primary border-b border-border pb-2 flex items-center gap-2">
            <Briefcase size={16} />
            <span>Career Targets & Skills</span>
          </h3>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="text-xs font-bold text-muted-foreground">Target Role</label>
              <input
                type="text"
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
                placeholder="e.g. Frontend Engineer, SDE-1"
                className="w-full p-3 bg-input/30 border border-border rounded-lg text-sm focus:outline-none focus:ring-1 focus:ring-primary"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-bold text-muted-foreground">Target Company</label>
              <input
                type="text"
                value={targetCompany}
                onChange={(e) => setTargetCompany(e.target.value)}
                placeholder="e.g. Google, Microsoft, Amazon"
                className="w-full p-3 bg-input/30 border border-border rounded-lg text-sm focus:outline-none focus:ring-1 focus:ring-primary"
              />
            </div>

            <div className="space-y-1.5 sm:col-span-2">
              <label className="text-xs font-bold text-muted-foreground">Technical Skills (Comma separated)</label>
              <input
                type="text"
                value={skills}
                onChange={(e) => setSkills(e.target.value)}
                placeholder="e.g. React, TypeScript, Python, FastAPI, Docker, SQL"
                className="w-full p-3 bg-input/30 border border-border rounded-lg text-sm focus:outline-none focus:ring-1 focus:ring-primary"
              />
            </div>
          </div>
        </div>

        {/* Social & Portfolio Links */}
        <div className="space-y-4">
          <h3 className="text-sm font-bold uppercase tracking-wider text-primary border-b border-border pb-2 flex items-center gap-2">
            <Globe size={16} />
            <span>Links & Bio</span>
          </h3>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="text-xs font-bold text-muted-foreground">GitHub Profile URL</label>
              <input
                type="url"
                value={github}
                onChange={(e) => setGithub(e.target.value)}
                placeholder="https://github.com/username"
                className="w-full p-3 bg-input/30 border border-border rounded-lg text-sm focus:outline-none focus:ring-1 focus:ring-primary"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-bold text-muted-foreground">LinkedIn Profile URL</label>
              <input
                type="url"
                value={linkedin}
                onChange={(e) => setLinkedin(e.target.value)}
                placeholder="https://linkedin.com/in/username"
                className="w-full p-3 bg-input/30 border border-border rounded-lg text-sm focus:outline-none focus:ring-1 focus:ring-primary"
              />
            </div>

            <div className="space-y-1.5 sm:col-span-2">
              <label className="text-xs font-bold text-muted-foreground">Bio / Elevator Pitch</label>
              <textarea
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                rows={3}
                placeholder="Brief summary of your passions, top projects, and engineering philosophy..."
                className="w-full p-3 bg-input/30 border border-border rounded-lg text-sm focus:outline-none focus:ring-1 focus:ring-primary"
              />
            </div>
          </div>
        </div>

        <div className="flex justify-end pt-2">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-6 py-2.5 bg-primary text-primary-foreground font-bold rounded-lg text-sm hover:bg-opacity-90 transition shadow-md shadow-primary/20 disabled:opacity-50"
          >
            <Save size={16} />
            <span>{saving ? 'Saving...' : 'Save Profile'}</span>
          </button>
        </div>
      </form>
    </div>
  )
}
