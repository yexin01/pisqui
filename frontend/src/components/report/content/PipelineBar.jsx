import { Building2, Globe, Clock } from 'lucide-react'
import './PipelineBar.css'

export function PipelineBar({ companyName, analysisType, generatedAt }) {
  const items = [
    { icon: Building2, label: companyName || '\u2014', sub: 'Company' },
    { icon: Globe, label: analysisType || 'Analysis', sub: 'Analysis Type' },
    { icon: Clock, label: new Date(generatedAt || Date.now()).toLocaleDateString(), sub: 'Generated' },
  ]

  return (
    <div className="rpt-pipeline-bar">
      {items.map((item, i) => (
        <div key={i} className="rpt-pipeline-bar-item">
          <item.icon size={18} strokeWidth={1.5} />
          <div>
            <div className="rpt-pipeline-bar-value">{item.label}</div>
            <div className="rpt-pipeline-bar-label">{item.sub}</div>
          </div>
        </div>
      ))}
    </div>
  )
}
