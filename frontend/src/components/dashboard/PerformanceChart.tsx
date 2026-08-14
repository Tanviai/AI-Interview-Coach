import type { PerformanceCategory } from '../../types/dashboard'

interface PerformanceChartProps {
  categories: PerformanceCategory[]
  loading?: boolean
}

function SkeletonBar() {
  return (
    <div className="space-y-2 animate-pulse">
      <div className="h-4 bg-muted/30 rounded w-1/3" />
      <div className="h-2.5 bg-muted/20 rounded-full" />
    </div>
  )
}

export default function PerformanceChart({ categories, loading }: PerformanceChartProps) {
  const chartCategories = categories.filter((c) => c.category !== 'overall')

  return (
    <div className="p-5 sm:p-6 bg-card rounded-xl border border-border shadow-sm">
      <h2 className="text-lg font-semibold mb-5">Performance Overview</h2>

      {loading ? (
        <div className="space-y-5">
          {Array.from({ length: 4 }).map((_, i) => (
            <SkeletonBar key={i} />
          ))}
        </div>
      ) : chartCategories.length === 0 || chartCategories.every((c) => c.score === 0) ? (
        <p className="text-sm text-muted-foreground">
          Complete interviews to see your performance breakdown.
        </p>
      ) : (
        <div className="space-y-4">
          {chartCategories.map((category) => (
            <div key={category.category}>
              <div className="flex items-center justify-between text-sm mb-1.5 gap-2">
                <span className="font-medium truncate">{category.label}</span>
                <span className="text-muted-foreground flex-shrink-0">{category.score.toFixed(0)}%</span>
              </div>
              <div className="h-2.5 rounded-full bg-muted/20 overflow-hidden">
                <div
                  className="h-full rounded-full bg-primary transition-all duration-500"
                  style={{ width: `${Math.min(category.score, 100)}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
