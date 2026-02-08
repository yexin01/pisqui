import { Document, Page, View, Text } from '@react-pdf/renderer'
import { styles } from './pdfStyles'
import { PDFCoverPage } from './PDFCoverPage'
import { PDFSection } from './PDFSection'
import { PDFAppendix } from './PDFAppendix'

export function PDFDocument({ reportData, metadata, sections, references = [] }) {
  return (
    <Document
      title={`${metadata.companyName} - ${metadata.analysisTypeName}`}
      author="PISQUI Strategic Intelligence"
      subject={metadata.analysisTypeName}
    >
      {/* Cover page */}
      <PDFCoverPage metadata={metadata} />

      {/* Table of Contents */}
      <Page size="A4" style={styles.page}>
        <Text style={styles.tocTitle}>Table of Contents</Text>
        {sections.map((s, i) => (
          <View key={s.key} style={styles.tocItem}>
            <Text style={styles.tocNumber}>{i + 1}</Text>
            <Text style={styles.tocLabel}>{s.label}</Text>
            <Text style={styles.tocPage}>{i + 3}</Text>
          </View>
        ))}
        <View style={styles.tocItem}>
          <Text style={styles.tocNumber}>{sections.length + 1}</Text>
          <Text style={styles.tocLabel}>Analytical Frameworks</Text>
          <Text style={styles.tocPage}>{sections.length + 3}</Text>
        </View>
        {references.length > 0 && (
          <View style={styles.tocItem}>
            <Text style={styles.tocNumber}>{sections.length + 2}</Text>
            <Text style={styles.tocLabel}>References & Sources</Text>
            <Text style={styles.tocPage}>{sections.length + 4}</Text>
          </View>
        )}
        <View style={styles.tocItem}>
          <Text style={styles.tocNumber}></Text>
          <Text style={styles.tocLabel}>Appendix</Text>
          <Text style={styles.tocPage}>{sections.length + (references.length > 0 ? 5 : 4)}</Text>
        </View>
        <View style={styles.pageFooter} fixed>
          <Text style={styles.pageFooterText}>{metadata.companyName}</Text>
          <Text style={styles.pageNumber} render={({ pageNumber }) => `${pageNumber}`} />
        </View>
      </Page>

      {/* Narrative sections */}
      {sections.map((s, idx) => (
        <PDFSection
          key={s.key}
          sectionNumber={idx + 1}
          label={s.label}
          tag={s.tag}
          text={reportData[s.key]}
          isExecSummary={s.key === 'executive_summary'}
          isRecommendation={s.key === 'recommendation'}
          metadata={metadata}
        />
      ))}

      {/* References page */}
      {references.length > 0 && (
        <Page size="A4" style={styles.page} wrap>
          <View style={styles.sectionHeader}>
            <View>
              <Text style={styles.sectionTag}>PROVENANCE</Text>
              <Text style={styles.sectionTitle}>
                <Text style={styles.sectionNumber}>{sections.length + 2}. </Text>
                References & Sources
              </Text>
            </View>
          </View>
          <Text style={styles.paragraph}>
            The following sources informed the analysis and are referenced throughout this report.
          </Text>
          {references.map((ref) => (
            <View key={ref.number} style={styles.referenceItem}>
              <Text style={styles.referenceNumber}>[{ref.number}]</Text>
              <Text style={styles.referenceText}>{ref.text}</Text>
              <Text style={styles.referenceBadge}>{ref.type}</Text>
            </View>
          ))}
          <View style={styles.pageFooter} fixed>
            <Text style={styles.pageFooterText}>{metadata?.companyName || ''}</Text>
            <Text style={styles.pageNumber} render={({ pageNumber }) => `${pageNumber}`} />
          </View>
        </Page>
      )}

      {/* Appendix */}
      <PDFAppendix reportData={reportData} metadata={metadata} />
    </Document>
  )
}
