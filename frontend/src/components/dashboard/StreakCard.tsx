import { Flame } from 'lucide-react'

interface StreakCardProps {
  currentStreak: number
  longestStreak: number
  loading?: boolean
}

export default function StreakCard({ currentStreak, longestStreak, loading }: StreakCardProps) {
  return (
    <div className="p-5 sm:p-6 bg-card rounded-xl border border-border shadow-sm">
      <div className="flex items-center gap-2 mb-4">
        <Flame size={20} className="text-orange-500" />
        <h2 className="text-lg font-semibold">Practice Streak</h2>
      </div>

      {loading ? (
        <div className="animate-pulse space-y-3">
          <div className="h-8 bg-muted/20 rounded w-1/2" />
          <div className="h-4 bg-muted/20 rounded w-2/3" />
        </div>
      ) : (
        <div className="space-y-3">
          <div>
            <p className="text-xs uppercase tracking-wider text-muted-foreground">Current Streak</p>
            <p className="text-3xl font-extrabold mt-1">
              {currentStreak} {currentStreak === 1 ? 'day' : 'days'} {currentStreak > 0 ? '🔥' : ''}
            </p>
          </div>
          <div className="pt-3 border-t border-border">
            <p className="text-xs uppercase tracking-wider text-muted-foreground">Longest Streak</p>
            <p className="text-lg font-semibold mt-1">{longestStreak} {longestStreak === 1 ? 'day' : 'days'}</p>
          </div>
          {currentStreak === 0 && (
            <p className="text-sm text-muted-foreground">
              Complete an interview today to start your streak.
            </p>
          )}
        </div>
      )}
    </div>
  )
}
