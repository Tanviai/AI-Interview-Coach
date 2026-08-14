import { useQuery } from '@tanstack/react-query'
import api from '../services/api'
import type {
  Achievement,
  DashboardPerformance,
  DashboardSummary,
  RecentInterview,
} from '../types/dashboard'

export function useDashboardSummary() {
  return useQuery({
    queryKey: ['dashboard', 'summary'],
    queryFn: async () => {
      const { data } = await api.get<DashboardSummary>('/dashboard/summary')
      return data
    },
  })
}

export function useDashboardPerformance() {
  return useQuery({
    queryKey: ['dashboard', 'performance'],
    queryFn: async () => {
      const { data } = await api.get<DashboardPerformance>('/dashboard/performance')
      return data
    },
  })
}

export function useRecentInterviews() {
  return useQuery({
    queryKey: ['dashboard', 'recent-interviews'],
    queryFn: async () => {
      const { data } = await api.get<RecentInterview[]>('/dashboard/recent-interviews')
      return data
    },
  })
}

export function useAchievements() {
  return useQuery({
    queryKey: ['dashboard', 'achievements'],
    queryFn: async () => {
      const { data } = await api.get<Achievement[]>('/dashboard/achievements')
      return data
    },
  })
}
