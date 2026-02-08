import { useState, useRef, useCallback } from 'react'
import { BarChart3, BookOpen } from 'lucide-react'
import { ReportThemeProvider } from '../theme/ThemeProvider'
import { useReportTheme } from '../theme/useTheme'
import { getSections } from '../utils/sectionRegistry'
import { CoverPage } from './CoverPage'
import { Section } from './Section'
import { Appendix } from './Appendix'
import { ViewModeSwitcher } from './ViewModeSwitcher'
import { PageContainer } from './PageContainer'
import { TableOfContents } from './TableOfContents'
import { RichText } from '../content/RichText'
import { ExecutiveSummary } from '../content/ExecutiveSummary'
import { RecommendationBox } from '../content/RecommendationBox'
import { ConfidenceMeter } from '../content/ConfidenceMeter'
import { AssumptionBox } from '../content/AssumptionBox'
import { RiskBox } from '../content/RiskBox'
import { KillCriteriaList } from '../content/KillCriteriaList'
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
  // Also pull from pipeline specialist sources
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

function ReportShellInner({ reportData, analysisType, metadata }) {
  const { theme, toggleTheme } = useReportTheme()
  const [currentPage, setCurrentPage] = useState(1)
  const [pdfLoading, setPdfLoading] = useState(false)
  const pagesRef = useRef(null)
  const sections = getSections(analysisType)
  const references = extractReferences(reportData)

  const handleExportPDF = async () => {
    setPdfLoading(true)
    try {
      const { generatePDF } = await import('../pdf/generatePDF')
      await generatePDF({ reportData, metadata, sections, references })
    } catch (err) {
      console.error('PDF generation failed:', err)
      alert('Failed to generate PDF. Please try again.')
    } finally {
      setPdfLoading(false)
    }
  }

  // Always render charts (framework section)
  const hasSwot = reportData?.swot_analysis && typeof reportData.swot_analysis === 'object' && Object.keys(reportData.swot_analysis).length > 0
  const hasPestel = reportData?.pestel_analysis && typeof reportData.pestel_analysis === 'object' && Object.keys(reportData.pestel_analysis).length > 0
  const hasFiveForces = reportData?.porters_five_forces && typeof reportData.porters_five_forces === 'object' && Object.keys(reportData.porters_five_forces).length > 0
  const hasAttractiveness = reportData?.market_attractiveness_score && typeof reportData.market_attractiveness_score === 'object' && Object.keys(reportData.market_attractiveness_score).length > 0

  const renderSectionContent = (sectionKey, accent) => {
    const content = reportData[sectionKey]
    const sectionRefs = references.length > 0 ? references.filter((_, i) => i < 3) : []

    switch (sectionKey) {
      case 'executive_summary':
        return <ExecutiveSummary text={content} confidenceLevel={metadata.confidenceLevel} />
      case 'recommendation':
        return <RecommendationBox text={content} accent={accent} />
      case 'confidence_assessment':
        return (
          <>
            <div style={{ display: 'flex', justifyContent: 'center', marginBottom: 'var(--rpt-sp-6)' }}>
              <ConfidenceMeter level={metadata.confidenceLevel} />
            </div>
            <RichText text={content} accent={accent} />
          </>
        )
      case 'key_assumptions':
        return <AssumptionBox assumptions={content} accent={accent} />
      case 'key_risks':
        return <RiskBox risks={content} accent={accent} />
      case 'kill_criteria':
        return <KillCriteriaList criteria={content} accent={accent} />
      default:
        return <RichText text={content} accent={accent} />
    }
  }

  // Build page list for paginated mode
  const pages = []

  // Page 1: Cover
  pages.push({ id: 'cover', content: (
    <CoverPage
      companyName={metadata.companyName}
      analysisTypeName={metadata.analysisTypeName}
      confidenceLevel={metadata.confidenceLevel}
      generatedAt={metadata.generatedAt}
    />
  )})

  // Page 2: TOC
  pages.push({ id: 'toc', content: (
    <TableOfContents sections={sections} hasCharts={true} hasReferences={references.length > 0} />
  )})

  // Pages 3+: Narrative sections
  sections.forEach((s, idx) => {
    pages.push({ id: s.key, content: (
      <Section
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
    )})
  })

  // Analytical Frameworks page (always shown)
  pages.push({ id: 'analytics', content: (
    <Section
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
  )})

  // References page (if any)
  if (references.length > 0) {
    pages.push({ id: 'references', content: (
      <Section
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
    )})
  }

  // Appendix page
  pages.push({ id: 'appendix', content: (
    <Appendix reportData={reportData} methodology={true} />
  )})

  const totalPages = pages.length

  const handlePageChange = useCallback((page) => {
    const clamped = Math.max(1, Math.min(page, totalPages))
    setCurrentPage(clamped)
    // Scroll to top of report
    if (pagesRef.current) {
      pagesRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }, [totalPages])

  return (
    <div className="rpt-shell" data-report-theme={theme} ref={pagesRef}>
      <div className="rpt-toolbar">
        <ViewModeSwitcher
          onExportPDF={handleExportPDF}
          pdfLoading={pdfLoading}
          theme={theme}
          onToggleTheme={toggleTheme}
          currentPage={currentPage}
          totalPages={totalPages}
          onPageChange={handlePageChange}
        />
      </div>

      <div className="rpt-layout">
        <main className="rpt-layout-main rpt-layout-main--paginated">
          <PageContainer
            pageNumber={currentPage}
            companyName={metadata.companyName}
            totalPages={totalPages}
          >
            {pages[currentPage - 1]?.content}
          </PageContainer>

          {/* Bottom page navigation */}
          <div className="rpt-bottom-nav">
            <button
              className="rpt-bottom-nav-btn"
              onClick={() => handlePageChange(currentPage - 1)}
              disabled={currentPage <= 1}
            >
              Previous
            </button>
            <div className="rpt-bottom-nav-pages">
              {pages.map((_, i) => (
                <button
                  key={i}
                  className={`rpt-bottom-nav-dot ${currentPage === i + 1 ? 'rpt-bottom-nav-dot--active' : ''}`}
                  onClick={() => handlePageChange(i + 1)}
                  title={`Page ${i + 1}`}
                />
              ))}
            </div>
            <button
              className="rpt-bottom-nav-btn"
              onClick={() => handlePageChange(currentPage + 1)}
              disabled={currentPage >= totalPages}
            >
              Next
            </button>
          </div>
        </main>
      </div>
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
