import { Award, Star, Trophy } from 'lucide-react'
import type { Achievement } from '../../types/dashboard'

interface AchievementCardProps {
  achievements: Achievement[]
  loading?: boolean
}

const ACHIEVEMENT_ICONS: Record<string, string> = {
  first_interview: '🏆',
  interviews_5: '🎯',
  interviews_10: '💎',
  streak_7: '🔥',
  streak_30: '⚡',
  score_80: '⭐',
  score_90: '🌟',
}

function getIcon(key: string) {
  return ACHIEVEMENT_ICONS[key] || '🏅'
}

export default function AchievementCard({ achievements, loading }: AchievementCardProps) {
  return (
    <div className="p-5 sm:p-6 bg-card rounded-xl border border-border shadow-sm">
      <div className="flex items-center gap-2 mb-4">
        <Award size={20} className="text-primary" />
        <h2 className="text-lg font-semibold">Achievements</h2>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 animate-pulse">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="h-16 bg-muted/20 rounded-lg" />
          ))}
        </div>
      ) : achievements.length === 0 ? (
        <div className="text-center py-6">
          <Trophy size={32} className="mx-auto text-muted-foreground/50 mb-3" />
          <p className="text-sm text-muted-foreground">
            No achievements yet. Complete interviews to unlock badges.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {achievements.map((achievement) => (
            <div
              key={achievement.id}
              className="flex items-start gap-3 p-3 rounded-lg border border-border/60 bg-muted/10"
            >
              <span className="text-2xl flex-shrink-0" role="img" aria-hidden="true">
                {getIcon(achievement.achievement_key)}
              </span>
              <div className="min-w-0">
                <p className="text-sm font-semibold truncate">{achievement.title}</p>
                <p className="text-xs text-muted-foreground mt-0.5 line-clamp-2">
                  {achievement.description}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}

      {!loading && achievements.length > 0 && (
        <div className="mt-4 flex items-center gap-1 text-xs text-muted-foreground">
          <Star size={12} />
          <span>{achievements.length} badge{achievements.length !== 1 ? 's' : ''} earned</span>
        </div>
      )}
    </div>
  )
}
