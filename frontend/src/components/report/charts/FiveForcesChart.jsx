import { useMemo } from 'react'
import { RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer, Tooltip } from 'recharts'
import { toFiveForcesRadarData } from '../utils/chartDataAdapters'
import './FiveForcesChart.css'

export function FiveForcesChart({ data }) {
  const chartData = useMemo(() => toFiveForcesRadarData(data), [data])
  if (!chartData) return null

  return (
    <div className="rpt-chart-card">
      <h4 className="rpt-chart-title">Porter's Five Forces</h4>
      <div className="rpt-forces-chart">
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
              stroke="var(--rpt-chart-3)"
              fill="var(--rpt-chart-3)"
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

      {/* Force rationales */}
      <div className="rpt-forces-rationales">
        {chartData.map(d => (
          d.rationale && (
            <div key={d.dimension} className="rpt-force-rationale">
              <div className="rpt-force-rationale-header">
                <span className="rpt-force-label">{d.dimension}</span>
                <span className="rpt-force-score">{d.score}/5</span>
              </div>
              <p className="rpt-force-text">{d.rationale}</p>
            </div>
          )
        ))}
      </div>
    </div>
  )
}
