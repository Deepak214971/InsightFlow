import type { Health } from '../types'
import Badge from './Badge'

const LABELS: Array<[keyof Health, string]> = [
  ['schedule', 'Schedule'],
  ['dependencies', 'Dependencies'],
  ['risks', 'Risks'],
  ['team_activity', 'Team Activity'],
]

export default function HealthGrid({ health }: { health: Health }) {
  return (
    <div className="health-grid">
      {LABELS.map(([key, label]) => {
        const value = health[key] as string
        return (
          <div className="health-item" key={key}>
            <span className="dot" style={{ background: `var(--${value})` }} />
            <span className="label">{label}</span>
            <div className="value">
              <Badge text={value} tone={value as 'green' | 'yellow' | 'red'} />
            </div>
          </div>
        )
      })}
    </div>
  )
}
