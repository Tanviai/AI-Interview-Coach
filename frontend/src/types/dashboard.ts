export interface DashboardSummary {
  total_interviews: number
  average_score: number
  best_score: number
  current_streak: number
  longest_streak: number
  completed_interviews: number
}

export interface PerformanceCategory {
  category: string
  label: string
  score: number
}

export interface DashboardPerformance {
  categories: PerformanceCategory[]
  strengths: string[]
  weaknesses: string[]
}

export interface RecentInterview {
  id: number
  type: string
  role: string
  company: string | null
  difficulty: string
  score: number | null
  status: string
  created_at: string
  completed_at: string | null
}

export interface Achievement {
  id: number
  achievement_key: string
  title: string
  description: string
  unlocked_at: string
}
