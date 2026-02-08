import { Page, View, Text } from '@react-pdf/renderer'
import { styles } from './pdfStyles'

export function PDFAppendix({ reportData, metadata }) {
  const appendix = reportData?.appendix || {}

  const frameworks = appendix.frameworks_applied || []
  const notConducted = appendix.analyses_not_conducted || []
  const sources = appendix.data_sources || []
  const limitations = appendix.key_limitations || []
  const coverage = reportData?.analytical_coverage || ''

  return (
    <Page size="A4" style={styles.page} wrap>
      <Text style={styles.appendixTitle}>Appendix — Analytical Coverage &amp; Limitations</Text>

      {/* Methodology */}
      <View style={{ marginBottom: 16 }}>
        <Text style={styles.appendixSubtitle}>Methodology</Text>
        <Text style={styles.methodologyText}>
          This report was produced by a multi-agent AI pipeline consisting of specialized
          analysts (Strategy, GTM, Risk, Finance), a cross-validation Reviewer, and a
          Moderator responsible for final synthesis. All claims were independently verified
          against source materials through an automated grounding process.
        </Text>
        {coverage ? <Text style={styles.methodologyText}>{coverage}</Text> : null}
      </View>

      {frameworks.length > 0 && (
        <View style={{ marginBottom: 16 }}>
          <Text style={styles.appendixSubtitle}>Frameworks Applied</Text>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap' }}>
            {frameworks.map((f, i) => (
              <Text key={i} style={styles.appendixBadge}>
                {typeof f === 'string' ? f : f.name || JSON.stringify(f)}
              </Text>
            ))}
          </View>
        </View>
      )}

      {notConducted.length > 0 && (
        <View style={{ marginBottom: 16 }}>
          <Text style={styles.appendixSubtitle}>Analyses Not Conducted</Text>
          {notConducted.map((a, i) => (
            <Text key={i} style={styles.appendixItem}>
              {typeof a === 'string' ? a : `${a.name || ''}${a.reason ? `: ${a.reason}` : ''}`}
            </Text>
          ))}
        </View>
      )}

      {sources.length > 0 && (
        <View style={{ marginBottom: 16 }}>
          <Text style={styles.appendixSubtitle}>Data Sources</Text>
          {sources.map((s, i) => {
            if (typeof s === 'string') {
              return <Text key={i} style={styles.appendixItem}>{s}</Text>
            }
            const title = s.title || s.name || 'Source'
            const desc = s.description || ''
            const type = s.source_type || s.type || ''
            const formatted = `${title}${type ? ` (${type})` : ''}${desc ? ` — ${desc}` : ''}`
            return <Text key={i} style={styles.appendixItem}>{formatted}</Text>
          })}
        </View>
      )}

      {limitations.length > 0 && (
        <View style={{ marginBottom: 16 }}>
          <Text style={styles.appendixSubtitle}>Key Limitations</Text>
          {limitations.map((l, i) => (
            <Text key={i} style={styles.appendixItem}>
              {typeof l === 'string' ? l : JSON.stringify(l)}
            </Text>
          ))}
        </View>
      )}

      {/* Disclaimer */}
      <Text style={styles.disclaimerText}>
        This analysis is produced by automated AI agents and should not be treated as definitive
        consulting advice. All strategic decisions should be validated with domain experts and
        primary data sources.
      </Text>

      <View style={styles.pageFooter} fixed>
        <Text style={styles.pageFooterText}>{metadata?.companyName || ''}</Text>
        <Text style={styles.pageNumber} render={({ pageNumber }) => `${pageNumber}`} />
      </View>
    </Page>
  )
}
