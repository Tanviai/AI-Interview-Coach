import { AlertTriangle, TrendingUp } from 'lucide-react'

interface WeaknessCardProps {
  weaknesses: string[]
  strengths: string[]
  loading?: boolean
}

export default function WeaknessCard({ weaknesses, strengths, loading }: WeaknessCardProps) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 sm:gap-6">
      <div className="p-5 sm:p-6 bg-card rounded-xl border border-border shadow-sm">
        <div className="flex items-center gap-2 mb-4">
          <TrendingUp size={18} className="text-emerald-500" />
          <h2 className="text-lg font-semibold">Strengths</h2>
        </div>
        {loading ? (
          <div className="space-y-2 animate-pulse">
            {Array.from({ length: 3 }).map((_, i) => (
              <div key={i} className="h-4 bg-muted/20 rounded" />
            ))}
          </div>
        ) : (
          <ul className="space-y-2">
            {Array.from(new Set(strengths)).map((item, idx) => (
              <li key={`${item}-${idx}`} className="text-sm flex items-start gap-2">
                <span className="text-emerald-500 mt-0.5">✓</span>
                <span>{item}</span>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="p-5 sm:p-6 bg-card rounded-xl border border-border shadow-sm">
        <div className="flex items-center gap-2 mb-4">
          <AlertTriangle size={18} className="text-amber-500" />
          <h2 className="text-lg font-semibold">Weak Areas</h2>
        </div>
        {loading ? (
          <div className="space-y-2 animate-pulse">
            {Array.from({ length: 3 }).map((_, i) => (
              <div key={i} className="h-4 bg-muted/20 rounded" />
            ))}
          </div>
        ) : (
          <ul className="space-y-2">
            {Array.from(new Set(weaknesses)).map((item, idx) => (
              <li key={`${item}-${idx}`} className="text-sm flex items-start gap-2">
                <span className="text-amber-500 mt-0.5">⚠</span>
                <span>{item}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
