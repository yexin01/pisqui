import { useMemo } from 'react'
import { RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer, Tooltip } from 'recharts'
import { toPESTELRadarData } from '../utils/chartDataAdapters'
import './PESTELChart.css'

export function PESTELChart({ data }) {
  const chartData = useMemo(() => toPESTELRadarData(data), [data])
  if (!chartData) return null

  return (
    <div className="rpt-chart-card">
      <h4 className="rpt-chart-title">PESTEL Analysis</h4>
      <div className="rpt-pestel-chart">
        <ResponsiveContainer width="100%" height={320}>
          <RadarChart data={chartData} cx="50%" cy="50%" outerRadius="70%">
            <PolarGrid stroke="var(--rpt-chart-grid)" />
            <PolarAngleAxis
              dataKey="dimension"
              tick={{ fill: 'var(--rpt-text-muted)', fontSize: 12, fontWeight: 600 }}
            />
            <PolarRadiusAxis
              domain={[0, 5]}
              tickCount={6}
              tick={{ fill: 'var(--rpt-text-faint)', fontSize: 10 }}
              axisLine={false}
            />
            <Radar
              dataKey="score"
              stroke="var(--rpt-chart-1)"
              fill="var(--rpt-chart-1)"
              fillOpacity={0.15}
              strokeWidth={2}
            />
            <Tooltip
              contentStyle={{
                background: 'var(--rpt-bg-elevated)',
                border: '1px solid var(--rpt-border)',
                borderRadius: 8,
                color: 'var(--rpt-text-primary)',
                fontSize: 13,
              }}
              formatter={(value) => [`${value}/5`, 'Score']}
            />
          </RadarChart>
        </ResponsiveContainer>
      </div>

      {/* Factor details */}
      <div className="rpt-pestel-factors">
        {chartData.map(d => (
          d.factors.length > 0 && (
            <div key={d.dimension} className="rpt-pestel-factor-group">
              <span className="rpt-pestel-factor-label">
                {d.dimension} ({d.score}/5)
              </span>
              <ul className="rpt-pestel-factor-list">
                {d.factors.slice(0, 3).map((f, j) => <li key={j}>{f}</li>)}
              </ul>
            </div>
          )
        ))}
      </div>
    </div>
  )
}
