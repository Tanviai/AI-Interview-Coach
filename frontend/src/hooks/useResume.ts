import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../services/api'

export interface ParsedResumeData {
  name: string | null
  email: string | null
  phone: string | null
  location: string | null
  professional_summary: string | null
  education: Array<{
    institution: string
    degree: string
    major: string
    graduation_year: string | null
  }>
  work_experience: Array<{
    company: string
    role: string
    duration: string
    description: string
  }>
  projects: Array<{
    title: string
    description: string
  }>
  technical_skills: string[]
  certifications: string[]
  achievements: string[]
  links: string[]
}

export interface ATSAnalysisResult {
  ats_score: number
  strengths: string[]
  weaknesses: string[]
  missing_sections: string[]
  keyword_suggestions: string[]
  formatting_suggestions: string[]
  skill_matches: string[]
}

export interface ResumeData {
  id: number
  user_id: number
  filename: string
  file_size: number
  extracted_text: string | null
  parsed_data: ParsedResumeData | null
  ats_analysis: ATSAnalysisResult | null
  ats_score: number
  created_at: string
  updated_at: string
}

export interface JobMatchResult {
  match_score: number
  matched_skills: string[]
  missing_skills: string[]
  important_keywords: string[]
  recommendations: string[]
  relevant_experience: string[]
}

export function useResume() {
  return useQuery<ResumeData, Error>({
    queryKey: ['resume', 'me'],
    queryFn: async () => {
      const { data } = await api.get<ResumeData>('/resume/me')
      return data
    },
    retry: false, // Don't retry on 404
  })
}

export function useUploadResume() {
  const queryClient = useQueryClient()
  return useMutation<ResumeData, Error, File>({
    mutationFn: async (file: File) => {
      const formData = new FormData()
      formData.append('file', file)
      const { data } = await api.post<ResumeData>('/resume/upload', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      })
      return data
    },
    onSuccess: (data) => {
      queryClient.setQueryData(['resume', 'me'], data)
      queryClient.invalidateQueries({ queryKey: ['dashboard'] }) // Invalidate dashboard query to update stats
    },
  })
}

export function useMatchJobDescription() {
  return useMutation<JobMatchResult, Error, string>({
    mutationFn: async (jobDescription: string) => {
      const { data } = await api.post<JobMatchResult>('/resume/analyze-job', {
        job_description: jobDescription,
      })
      return data
    },
  })
}
