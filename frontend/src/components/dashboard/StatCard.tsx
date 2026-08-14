import { LucideIcon } from 'lucide-react'

interface StatCardProps {
  label: string
  value: string | number
  icon: LucideIcon
  accent?: string
}

export default function StatCard({ label, value, icon: Icon, accent }: StatCardProps) {
  return (
    <div className="p-5 sm:p-6 bg-card rounded-xl border border-border shadow-sm hover:shadow-md transition">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs sm:text-sm font-medium text-muted-foreground uppercase tracking-wider">
            {label}
          </p>
          <p className={`mt-2 text-2xl sm:text-3xl font-extrabold tracking-tight truncate ${accent || ''}`}>
            {value}
          </p>
        </div>
        <div className="p-2.5 rounded-lg bg-primary/10 text-primary flex-shrink-0">
          <Icon size={20} />
        </div>
      </div>
    </div>
  )
}
