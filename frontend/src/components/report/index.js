// Report Design System — Barrel Export

// Theme
export { ReportThemeProvider } from './theme/ThemeProvider'
export { useReportTheme } from './theme/useTheme'

// Layout
export { ReportShell } from './layout/ReportShell'
export { CoverPage } from './layout/CoverPage'
export { Section } from './layout/Section'
export { SectionNav } from './layout/SectionNav'
export { Appendix } from './layout/Appendix'
export { ViewModeSwitcher } from './layout/ViewModeSwitcher'
export { PageContainer } from './layout/PageContainer'
export { TableOfContents } from './layout/TableOfContents'
export { LatexPageViewer } from './layout/LatexPageViewer'

// Content
export { RichText } from './content/RichText'
export { ExecutiveSummary } from './content/ExecutiveSummary'
export { KeyTakeaway } from './content/KeyTakeaway'
export { KPIBlock } from './content/KPIBlock'
export { AssumptionBox } from './content/AssumptionBox'
export { RiskBox } from './content/RiskBox'
export { RecommendationBox } from './content/RecommendationBox'
export { ConfidenceMeter } from './content/ConfidenceMeter'
export { PipelineBar } from './content/PipelineBar'
export { KillCriteriaList } from './content/KillCriteriaList'

// Charts
export { SWOTChart } from './charts/SWOTChart'
export { PESTELChart } from './charts/PESTELChart'
export { FiveForcesChart } from './charts/FiveForcesChart'
export { AttractivenessChart } from './charts/AttractivenessChart'
export { MarketSizeChart } from './charts/MarketSizeChart'
export { CompetitiveMatrix } from './charts/CompetitiveMatrix'
export { RiskHeatmap } from './charts/RiskHeatmap'
export { EntryModeComparison } from './charts/EntryModeComparison'

// Utils
export { getSections, MARKET_ENTRY_SECTIONS } from './utils/sectionRegistry'
export { toPESTELRadarData, toFiveForcesRadarData, toAttractivenessBarData } from './utils/chartDataAdapters'
