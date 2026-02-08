import { useMemo } from 'react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, ResponsiveContainer, Cell, LabelList } from 'recharts'
import { toAttractivenessBarData } from '../utils/chartDataAdapters'
import './AttractivenessChart.css'

const COLORS = [
  'var(--rpt-chart-1)',
  'var(--rpt-chart-2)',
  'var(--rpt-chart-3)',
  'var(--rpt-chart-4)',
  'var(--rpt-chart-5)',
]

export function AttractivenessChart({ data }) {
  const chartData = useMemo(() => toAttractivenessBarData(data), [data])
  if (!chartData) return null

  return (
    <div className="rpt-chart-card">
      <h4 className="rpt-chart-title">Market Attractiveness</h4>

      {chartData.overall > 0 && (
        <div className="rpt-attractiveness-overall">
          <span className="rpt-attractiveness-score">{chartData.overall}</span>
          <span className="rpt-attractiveness-label">/ 5 Overall Score</span>
        </div>
      )}

      <div className="rpt-attractiveness-bars">
        <ResponsiveContainer width="100%" height={chartData.bars.length * 52 + 20}>
          <BarChart
            data={chartData.bars}
            layout="vertical"
            margin={{ top: 0, right: 40, bottom: 0, left: 140 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="var(--rpt-chart-grid)" horizontal={false} />
            <XAxis type="number" domain={[0, 5]} tickCount={6}
              tick={{ fill: 'var(--rpt-text-faint)', fontSize: 11 }}
              axisLine={{ stroke: 'var(--rpt-chart-grid)' }}
            />
            <YAxis
              type="category" dataKey="label" width={130}
              tick={{ fill: 'var(--rpt-text-secondary)', fontSize: 13, fontWeight: 500 }}
              axisLine={false} tickLine={false}
            />
            <Bar dataKey="value" radius={[0, 4, 4, 0]} barSize={24}>
              {chartData.bars.map((entry, idx) => (
                <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
              ))}
              <LabelList
                dataKey="value"
                position="right"
                formatter={(v) => `${v}/5`}
                style={{ fill: 'var(--rpt-text-primary)', fontSize: 12, fontWeight: 700 }}
              />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
