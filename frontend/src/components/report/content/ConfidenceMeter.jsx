import './ConfidenceMeter.css'

const LEVELS = {
  high:   { pct: 85, label: 'High Confidence' },
  medium: { pct: 55, label: 'Medium Confidence' },
  low:    { pct: 25, label: 'Low Confidence' },
}

export function ConfidenceMeter({ level, size = 140 }) {
  const normalized = (level || 'medium').toLowerCase()
  const c = LEVELS[normalized] || LEVELS.medium
  const radius = (size / 2) - 16
  const circumference = 2 * Math.PI * radius

  const variant = normalized === 'high' ? 'success' : normalized === 'low' ? 'danger' : 'warning'

  return (
    <div className="rpt-confidence-meter">
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
        <circle
          cx={size / 2} cy={size / 2} r={radius}
          fill="none"
          stroke="var(--rpt-border)"
          strokeWidth="8"
        />
        <circle
          cx={size / 2} cy={size / 2} r={radius}
          fill="none"
          className={`rpt-confidence-ring rpt-confidence-ring--${variant}`}
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={circumference - (c.pct / 100) * circumference}
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
        />
        <text
          x={size / 2} y={size / 2 - 4}
          textAnchor="middle"
          className={`rpt-confidence-value rpt-confidence-value--${variant}`}
          fontSize="28" fontWeight="700"
        >
          {c.pct}%
        </text>
        <text
          x={size / 2} y={size / 2 + 18}
          textAnchor="middle"
          className="rpt-confidence-label"
          fontSize="11" fontWeight="500"
        >
          {c.label.toUpperCase()}
        </text>
      </svg>
    </div>
  )
}
