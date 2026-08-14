import { Link } from 'react-router-dom'
import { AlertCircle, Award, Flame, Sparkles, Target, TrendingUp } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import {
  useAchievements,
  useDashboardPerformance,
  useDashboardSummary,
  useRecentInterviews,
} from '../hooks/useDashboard'
import AchievementCard from '../components/dashboard/AchievementCard'
import PerformanceChart from '../components/dashboard/PerformanceChart'
import RecentInterviews from '../components/dashboard/RecentInterviews'
import StatCard from '../components/dashboard/StatCard'
import StreakCard from '../components/dashboard/StreakCard'
import WeaknessCard from '../components/dashboard/WeaknessCard'

export default function Dashboard() {
  const { user } = useAuth()
  const summaryQuery = useDashboardSummary()
  const performanceQuery = useDashboardPerformance()
  const recentQuery = useRecentInterviews()
  const achievementsQuery = useAchievements()

  const displayName =
    user?.profile?.first_name || user?.email.split('@')[0] || 'there'

  const isLoading =
    summaryQuery.isLoading ||
    performanceQuery.isLoading ||
    recentQuery.isLoading ||
    achievementsQuery.isLoading

  const hasError =
    summaryQuery.isError ||
    performanceQuery.isError ||
    recentQuery.isError ||
    achievementsQuery.isError

  const summary = summaryQuery.data
  const performance = performanceQuery.data
  const recentInterviews = recentQuery.data ?? []
  const achievements = achievementsQuery.data ?? []

  const hasInterviews = (summary?.total_interviews ?? 0) > 0

  return (
    <div className="space-y-6 sm:space-y-8 max-w-full overflow-x-hidden">
      {/* Welcome header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
            Hello, {displayName} 👋
          </h1>
          <p className="text-muted-foreground mt-1 text-sm sm:text-base">
            Track your interview progress and keep your streak alive.
          </p>
        </div>
        <Link
          to="/interview"
          className="inline-flex items-center justify-center gap-2 px-5 py-2.5 bg-primary text-primary-foreground rounded-lg text-sm font-semibold hover:bg-opacity-90 transition shadow-lg shadow-primary/20 flex-shrink-0"
        >
          <Sparkles size={16} />
          Start Interview
        </Link>
      </div>

      {hasError && (
        <div className="p-4 rounded-lg bg-destructive/10 border border-destructive/20 text-destructive text-sm flex items-center gap-3">
          <AlertCircle size={18} className="flex-shrink-0" />
          <span>Unable to load dashboard data. Please refresh the page.</span>
        </div>
      )}

      {/* Statistics cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 sm:gap-6">
        <StatCard
          label="Interviews"
          value={summary?.total_interviews ?? 0}
          icon={Award}
        />
        <StatCard
          label="Avg Score"
          value={`${(summary?.average_score ?? 0).toFixed(0)}%`}
          icon={TrendingUp}
        />
        <StatCard
          label="Current Streak"
          value={`${summary?.current_streak ?? 0}${(summary?.current_streak ?? 0) > 0 ? ' 🔥' : ''}`}
          icon={Flame}
          accent="text-orange-500"
        />
        <StatCard
          label="Best Score"
          value={`${(summary?.best_score ?? 0).toFixed(0)}%`}
          icon={Target}
        />
      </div>

      {!hasInterviews && !isLoading && (
        <div className="p-8 sm:p-10 bg-card rounded-xl border border-border text-center">
          <Sparkles size={40} className="mx-auto text-primary mb-4" />
          <h2 className="text-xl font-bold">No interviews yet</h2>
          <p className="text-muted-foreground mt-2 mb-6 max-w-md mx-auto">
            Start your first mock interview to unlock performance insights, streak tracking, and achievements.
          </p>
          <Link
            to="/interview"
            className="inline-flex items-center justify-center px-6 py-3 bg-primary text-primary-foreground rounded-lg text-sm font-semibold hover:bg-opacity-90 transition"
          >
            Start Interview
          </Link>
        </div>
      )}

      {/* Main dashboard grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 sm:gap-6">
        <div className="lg:col-span-2 space-y-4 sm:space-y-6">
          <PerformanceChart
            categories={performance?.categories ?? []}
            loading={performanceQuery.isLoading}
          />
          <RecentInterviews
            interviews={recentInterviews}
            loading={recentQuery.isLoading}
          />
          <WeaknessCard
            strengths={performance?.strengths ?? []}
            weaknesses={performance?.weaknesses ?? []}
            loading={performanceQuery.isLoading}
          />
        </div>

        <div className="space-y-4 sm:space-y-6">
          <StreakCard
            currentStreak={summary?.current_streak ?? 0}
            longestStreak={summary?.longest_streak ?? 0}
            loading={summaryQuery.isLoading}
          />
          <AchievementCard
            achievements={achievements}
            loading={achievementsQuery.isLoading}
          />

          <div className="p-5 sm:p-6 bg-primary/5 rounded-xl border border-primary/20">
            <h3 className="font-semibold text-sm mb-2">Quick Stats</h3>
            <dl className="space-y-2 text-sm">
              <div className="flex justify-between gap-4">
                <dt className="text-muted-foreground">Completed</dt>
                <dd className="font-semibold">{summary?.completed_interviews ?? 0}</dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-muted-foreground">Longest Streak</dt>
                <dd className="font-semibold">{summary?.longest_streak ?? 0} days</dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-muted-foreground">Badges Earned</dt>
                <dd className="font-semibold">{achievements.length}</dd>
              </div>
            </dl>
          </div>
        </div>
      </div>
    </div>
  )
}
