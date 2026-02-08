import { useState, useRef, useMemo } from 'react'
import { BarChart3, BookOpen, Download, Moon, Sun, List } from 'lucide-react'
import { ReportThemeProvider } from '../theme/ThemeProvider'
import { useReportTheme } from '../theme/useTheme'
import { getSections } from '../utils/sectionRegistry'
import { CoverPage } from './CoverPage'
import { Section } from './Section'
import { Appendix } from './Appendix'
import { LatexPageViewer } from './LatexPageViewer'
import { RichText } from '../content/RichText'
import { ExecutiveSummary } from '../content/ExecutiveSummary'
import { ConfidenceMeter } from '../content/ConfidenceMeter'
import { SWOTChart } from '../charts/SWOTChart'
import { PESTELChart } from '../charts/PESTELChart'
import { FiveForcesChart } from '../charts/FiveForcesChart'
import { AttractivenessChart } from '../charts/AttractivenessChart'
import { MarketSizeChart } from '../charts/MarketSizeChart'
import { CompetitiveMatrix } from '../charts/CompetitiveMatrix'
import { RiskHeatmap } from '../charts/RiskHeatmap'
import { EntryModeComparison } from '../charts/EntryModeComparison'
import '../theme/tokens.css'
import './ReportShell.css'

/** Extract inline references from section text if any [N] markers present */
function extractReferences(reportData) {
  const refs = []
  const appendix = reportData?.appendix || {}
  const sources = appendix.data_sources || []
  sources.forEach((s, i) => {
    refs.push({
      number: i + 1,
      text: typeof s === 'string' ? s : s.title || s.name || JSON.stringify(s),
      type: typeof s === 'object' ? (s.source_type || s.type || 'research') : 'research',
    })
  })
  const specialist = reportData?.specialist_outputs?.roles || {}
  Object.values(specialist).forEach(role => {
    const raw = role?.raw_json || {}
    if (raw.data_sources && Array.isArray(raw.data_sources)) {
      raw.data_sources.forEach(s => {
        const text = typeof s === 'string' ? s : s.title || s.name || JSON.stringify(s)
        if (!refs.find(r => r.text === text)) {
          refs.push({
            number: refs.length + 1,
            text,
            type: typeof s === 'object' ? (s.source_type || 'research') : 'input',
          })
        }
      })
    }
  })
  return refs
}

function ReportShellInner({ reportData, analysisType, analysisId, metadata }) {
  const { theme, toggleTheme } = useReportTheme()
  const [pdfLoading, setPdfLoading] = useState(false)
  const shellRef = useRef(null)
  const sections = getSections(analysisType)
  const references = extractReferences(reportData)

  // Build the full table of contents entries
  const tocEntries = useMemo(() => {
    const entries = []
    sections.forEach((s, idx) => {
      entries.push({
        key: s.key,
        number: idx + 1,
        label: s.label,
        accent: s.accent,
      })
    })
    entries.push({
      key: 'analytical_frameworks',
      number: sections.length + 1,
      label: 'Analytical Frameworks',
      accent: 'var(--rpt-section-analytics)',
    })
    if (references.length > 0) {
      entries.push({
        key: 'references',
        number: sections.length + 2,
        label: 'References & Sources',
        accent: 'var(--rpt-section-confidence)',
      })
    }
    entries.push({
      key: 'appendix',
      number: entries.length + 1,
      label: 'Appendix',
      accent: 'var(--rpt-text-muted)',
    })
    return entries
  }, [sections, references.length])

  const scrollToSection = (key) => {
    const el = document.getElementById(`section-${key}`)
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }

  const handleExportPDF = async () => {
    setPdfLoading(true)
    try {
      // Try backend PDF generation first (server-side, no CDN dependency)
      if (analysisId) {
        try {
          const res = await fetch(`/analysis/${analysisId}/pdf`)
          if (res.ok) {
            const blob = await res.blob()
            const url = URL.createObjectURL(blob)
            const a = document.createElement('a')
            a.href = url
            a.download = `${(metadata.companyName || 'report').replace(/\s+/g, '-').toLowerCase()}-${metadata.analysisTypeName ? metadata.analysisTypeName.replace(/\s+/g, '-').toLowerCase() : 'analysis'}.pdf`
            document.body.appendChild(a)
            a.click()
            document.body.removeChild(a)
            URL.revokeObjectURL(url)
            return
          }
          console.warn('Backend PDF failed (status', res.status, '), falling back to client-side generation')
        } catch (backendErr) {
          console.warn('Backend PDF endpoint unreachable, trying client-side:', backendErr)
        }
      }
      // Fallback: client-side PDF generation
      console.log('Starting client-side PDF generation...')
      const { generatePDF } = await import('../pdf/generatePDF')
      await generatePDF({ reportData, metadata, sections, references })
      console.log('Client-side PDF generated successfully')
    } catch (err) {
      console.error('PDF generation failed:', err)
      alert(`PDF generation failed: ${err.message || 'Unknown error'}. Check the browser console for details.`)
    } finally {
      setPdfLoading(false)
    }
  }

  // Chart visibility
  const hasSwot = reportData?.swot_analysis && typeof reportData.swot_analysis === 'object' && Object.keys(reportData.swot_analysis).length > 0
  const hasPestel = reportData?.pestel_analysis && typeof reportData.pestel_analysis === 'object' && Object.keys(reportData.pestel_analysis).length > 0
  const hasFiveForces = reportData?.porters_five_forces && typeof reportData.porters_five_forces === 'object' && Object.keys(reportData.porters_five_forces).length > 0
  const hasAttractiveness = reportData?.market_attractiveness_score && typeof reportData.market_attractiveness_score === 'object' && Object.keys(reportData.market_attractiveness_score).length > 0

  const renderSectionContent = (sectionKey, accent) => {
    const content = reportData[sectionKey]

    switch (sectionKey) {
      case 'executive_summary':
        return <ExecutiveSummary text={content} confidenceLevel={metadata.confidenceLevel} />
      case 'key_risks':
        // Accept both string and object shapes from backend. If object, prefer
        // an array at `content.risks` with structured items.
        if (!content) return <RichText text={''} accent={accent} />
        if (typeof content === 'string') return <RichText text={content} accent={accent} />
        // content is an object
        const risksArr = Array.isArray(content.risks) ? content.risks : (content.list || [])
        if (!risksArr || risksArr.length === 0) return <RichText text={'No key risks identified.'} accent={accent} />
        return (
          <div className="rpt-key-risks">
            <div className="rpt-rt-list-block">
              {risksArr.map((r, i) => {
                if (typeof r === 'string') {
                  return (
                    <div key={i} className="rpt-rt-bullet-item">
                      <span className="rpt-rt-bullet-dot" />
                      <span className="rpt-rt-bullet-text">{r}</span>
                    </div>
                  )
                }
                const title = r.title || r.risk || r.name || `Risk ${i + 1}`
                const meta = []
                if (r.likelihood) meta.push(r.likelihood)
                if (r.impact) meta.push(r.impact)
                const metaText = meta.length > 0 ? ` (${meta.join(' • ')})` : ''
                const desc = r.description || r.mitigation || r.details || ''
                return (
                  <div key={i} className="rpt-rt-list-item-rich">
                    <div className="rpt-rt-list-num">{i + 1}</div>
                    <div className="rpt-rt-list-content">
                      <div className="rpt-rt-list-title">{title}{metaText}</div>
                      {desc && <div className="rpt-rt-list-desc">{desc}</div>}
                    </div>
                  </div>
                )
              })}
            </div>
          </div>
        )
      case 'confidence_assessment':
        return (
          <>
            <div style={{ display: 'flex', justifyContent: 'center', marginBottom: '24px' }}>
              <ConfidenceMeter level={metadata.confidenceLevel} />
            </div>
            <RichText text={content} accent={accent} />
          </>
        )
      default:
        return <RichText text={content} accent={accent} />
    }
  }

  // ── Build pages array for the LatexPageViewer ──

  const pagesArray = useMemo(() => {
    const pages = []

    // Page 0: Cover
    pages.push(
      <CoverPage
        key="cover"
        companyName={metadata.companyName}
        analysisTypeName={metadata.analysisTypeName}
        confidenceLevel={metadata.confidenceLevel}
        generatedAt={metadata.generatedAt}
      />
    )

    // Page 1: Table of Contents
    pages.push(
      <div key="toc" className="rpt-toc-page">
        <div className="rpt-toc">
          <h2 className="rpt-toc-title">Contents</h2>
          <div className="rpt-toc-rule" />
          <nav className="rpt-toc-list">
            {tocEntries.map((entry) => (
              <div key={entry.key} className="rpt-toc-item">
                <span className="rpt-toc-number">{entry.number}.</span>
                <span className="rpt-toc-label">{entry.label}</span>
                <span className="rpt-toc-dots" />
                <span className="rpt-toc-page-num">{entry.number + 2}</span>
              </div>
            ))}
          </nav>
        </div>
      </div>
    )

    // Pages 2..N: Section pages
    sections.forEach((s, idx) => {
      pages.push(
        <Section
          key={s.key}
          sectionKey={s.key}
          sectionNumber={idx + 1}
          label={s.label}
          tag={s.tag}
          accent={s.accent}
          icon={s.icon}
          highlight={s.highlight}
        >
          {renderSectionContent(s.key, s.accent)}
        </Section>
      )
    })

    // Analytical Frameworks page
    pages.push(
      <Section
        key="analytical_frameworks"
        sectionKey="analytical_frameworks"
        sectionNumber={sections.length + 1}
        label="Analytical Frameworks"
        tag="ANALYTICS"
        accent="var(--rpt-section-analytics)"
        icon={BarChart3}
      >
        <div className="rpt-charts-grid">
          {hasAttractiveness && <AttractivenessChart data={reportData.market_attractiveness_score} />}
          {hasSwot && <SWOTChart data={reportData.swot_analysis} />}
          {hasPestel && <PESTELChart data={reportData.pestel_analysis} />}
          {hasFiveForces && <FiveForcesChart data={reportData.porters_five_forces} />}
          <MarketSizeChart data={reportData} />
          <CompetitiveMatrix data={reportData} />
          <RiskHeatmap data={reportData} />
          <EntryModeComparison data={reportData} />
        </div>
      </Section>
    )

    // References page
    if (references.length > 0) {
      pages.push(
        <Section
          key="references"
          sectionKey="references"
          sectionNumber={sections.length + 2}
          label="References & Sources"
          tag="PROVENANCE"
          accent="var(--rpt-section-confidence)"
          icon={BookOpen}
        >
          <div className="rpt-references-section">
            <p className="rpt-references-intro">
              The following sources informed the analysis and are referenced throughout this report.
              Source types include uploaded documents, desk research, and analytical inference.
            </p>
            <ol className="rpt-references-list">
              {references.map((ref) => (
                <li key={ref.number} className="rpt-reference-item">
                  <span className="rpt-reference-number">[{ref.number}]</span>
                  <span className="rpt-reference-text">{ref.text}</span>
                  <span className={`rpt-reference-type rpt-reference-type--${ref.type}`}>
                    {ref.type}
                  </span>
                </li>
              ))}
            </ol>
          </div>
        </Section>
      )
    }

    // Appendix page
    pages.push(
      <Appendix key="appendix" reportData={reportData} methodology={true} />
    )

    return pages
  }, [reportData, sections, tocEntries, references, metadata, hasSwot, hasPestel, hasFiveForces, hasAttractiveness])

  return (
    <div className="rpt-shell" data-report-theme={theme} ref={shellRef}>
      <LatexPageViewer
        pages={pagesArray}
        companyName={metadata.companyName}
        reportTitle={metadata.analysisTypeName}
        theme={theme}
        onToggleTheme={toggleTheme}
        onExportPDF={handleExportPDF}
        pdfLoading={pdfLoading}
      />
    </div>
  )
}

export function ReportShell(props) {
  return (
    <ReportThemeProvider>
      <ReportShellInner {...props} />
    </ReportThemeProvider>
  )
}
