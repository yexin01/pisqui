import { Page, View, Text } from '@react-pdf/renderer'
import { styles } from './pdfStyles'
import { PDFRichText } from './PDFRichText'

export function PDFSection({ sectionNumber, label, tag, text, isExecSummary, isRecommendation, metadata }) {
  return (
    <Page size="A4" style={styles.page} wrap>
      <View style={styles.sectionHeader}>
        <View>
          <Text style={styles.sectionTag}>{tag}</Text>
          <Text style={styles.sectionTitle}>
            <Text style={styles.sectionNumber}>{sectionNumber}. </Text>
            {label}
          </Text>
        </View>
      </View>

      <View style={styles.sectionBody}>
        {isRecommendation ? (
          <View style={styles.recommendationBox}>
            <PDFRichText text={text} />
          </View>
        ) : (
          <PDFRichText text={text} isLead={isExecSummary} />
        )}
      </View>

      {/* Page footer */}
      <View style={styles.pageFooter} fixed>
        <Text style={styles.pageFooterText}>{metadata?.companyName || ''}</Text>
        <Text style={styles.pageNumber} render={({ pageNumber }) => `${pageNumber}`} />
      </View>
    </Page>
  )
}
