import { StyleSheet } from '@react-pdf/renderer'

const colors = {
  primary: '#1a1a2e',
  secondary: '#4a5568',
  muted: '#718096',
  faint: '#a0aec0',
  accent: '#bf4800',
  border: '#e2e5e9',
  borderLight: '#eef0f2',
  bgSurface: '#f8f9fa',
  success: '#0d7a4a',
  warning: '#b45309',
  danger: '#c53030',
  info: '#2b6cb0',
  white: '#ffffff',
}

export const styles = StyleSheet.create({
  page: {
    fontFamily: 'Inter',
    fontSize: 10,
    color: colors.primary,
    padding: '25mm',
    lineHeight: 1.6,
  },
  pageFooter: {
    position: 'absolute',
    bottom: '15mm',
    left: '25mm',
    right: '25mm',
    display: 'flex',
    flexDirection: 'row',
    justifyContent: 'space-between',
    borderTopWidth: 1,
    borderTopColor: colors.borderLight,
    paddingTop: 8,
  },
  pageFooterText: {
    fontSize: 8,
    color: colors.faint,
  },
  pageNumber: {
    fontSize: 8,
    fontWeight: 600,
    color: colors.muted,
  },

  // Cover page
  coverPage: {
    justifyContent: 'center',
    alignItems: 'center',
  },
  coverConfidential: {
    fontSize: 8,
    fontWeight: 600,
    letterSpacing: 2,
    textTransform: 'uppercase',
    color: colors.faint,
    borderWidth: 1,
    borderColor: colors.border,
    paddingVertical: 4,
    paddingHorizontal: 12,
    borderRadius: 3,
    marginBottom: 60,
  },
  coverType: {
    fontSize: 10,
    fontWeight: 600,
    letterSpacing: 1.5,
    textTransform: 'uppercase',
    color: colors.accent,
    marginBottom: 16,
  },
  coverTitle: {
    fontFamily: 'LibreBaskerville',
    fontSize: 36,
    fontWeight: 700,
    color: colors.primary,
    textAlign: 'center',
    marginBottom: 12,
  },
  coverSubtitle: {
    fontSize: 14,
    color: colors.secondary,
    textAlign: 'center',
    marginBottom: 48,
  },
  coverMeta: {
    width: 280,
    marginBottom: 48,
  },
  coverMetaRow: {
    display: 'flex',
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 8,
    borderBottomWidth: 1,
    borderBottomColor: colors.borderLight,
  },
  coverMetaLabel: {
    fontSize: 9,
    fontWeight: 500,
    textTransform: 'uppercase',
    letterSpacing: 0.8,
    color: colors.muted,
  },
  coverMetaValue: {
    fontSize: 9,
    fontWeight: 600,
    color: colors.primary,
  },
  coverRule: {
    width: 50,
    height: 2,
    backgroundColor: colors.accent,
    marginBottom: 16,
  },
  coverDisclaimer: {
    fontSize: 7,
    color: colors.faint,
    textAlign: 'center',
    maxWidth: 360,
    lineHeight: 1.5,
  },

  // Sections
  sectionHeader: {
    display: 'flex',
    flexDirection: 'row',
    alignItems: 'baseline',
    gap: 4,
    marginBottom: 12,
    paddingBottom: 8,
    borderBottomWidth: 2,
    borderBottomColor: colors.accent,
  },
  sectionTag: {
    fontSize: 0,
  },
  sectionTitle: {
    fontFamily: 'LibreBaskerville',
    fontSize: 20,
    fontWeight: 700,
    color: colors.primary,
  },
  sectionNumber: {
    color: colors.muted,
  },
  sectionBody: {
    fontSize: 10,
    lineHeight: 1.7,
    color: colors.secondary,
  },

  // Rich text
  paragraph: {
    fontSize: 10,
    lineHeight: 1.7,
    color: colors.secondary,
    marginBottom: 10,
  },
  leadParagraph: {
    fontFamily: 'LibreBaskerville',
    fontSize: 12,
    lineHeight: 1.7,
    color: colors.primary,
    marginBottom: 16,
    paddingBottom: 12,
    borderBottomWidth: 1,
    borderBottomColor: colors.borderLight,
  },
  listItem: {
    display: 'flex',
    flexDirection: 'row',
    gap: 8,
    marginBottom: 6,
    paddingLeft: 4,
  },
  listNumber: {
    fontSize: 9,
    fontWeight: 700,
    color: colors.accent,
    width: 18,
  },
  listText: {
    fontSize: 10,
    lineHeight: 1.6,
    color: colors.primary,
    flex: 1,
  },
  bulletDot: {
    width: 4,
    height: 4,
    borderRadius: 2,
    backgroundColor: colors.accent,
    marginTop: 5,
  },

  // Recommendation
  recommendationBox: {
    backgroundColor: 'rgba(191, 72, 0, 0.04)',
    borderLeftWidth: 2,
    borderLeftColor: colors.accent,
    borderRadius: 0,
    padding: 12,
    marginBottom: 12,
  },
  recommendationText: {
    fontSize: 11,
    fontWeight: 500,
    lineHeight: 1.6,
    color: colors.primary,
  },

  // Appendix
  appendixTitle: {
    fontFamily: 'LibreBaskerville',
    fontSize: 14,
    fontWeight: 700,
    color: colors.primary,
    marginBottom: 12,
    paddingBottom: 6,
    borderBottomWidth: 1,
    borderBottomColor: colors.border,
  },
  appendixSubtitle: {
    fontSize: 8,
    fontWeight: 600,
    textTransform: 'uppercase',
    letterSpacing: 0.8,
    color: colors.muted,
    marginBottom: 8,
  },
  appendixItem: {
    fontSize: 9,
    lineHeight: 1.5,
    color: colors.secondary,
    paddingVertical: 4,
    borderBottomWidth: 1,
    borderBottomColor: colors.borderLight,
  },
  appendixBadge: {
    fontSize: 8,
    fontWeight: 500,
    color: colors.info,
    paddingVertical: 2,
    paddingHorizontal: 6,
    borderRadius: 3,
    borderWidth: 1,
    borderColor: colors.info,
    marginRight: 6,
    marginBottom: 4,
  },

  // Charts (image)
  chartImage: {
    width: '100%',
    marginVertical: 12,
  },

  // TOC
  tocTitle: {
    fontFamily: 'LibreBaskerville',
    fontSize: 24,
    fontWeight: 700,
    color: colors.primary,
    marginBottom: 32,
    paddingBottom: 8,
    borderBottomWidth: 2,
    borderBottomColor: colors.accent,
  },
  tocItem: {
    display: 'flex',
    flexDirection: 'row',
    alignItems: 'baseline',
    paddingVertical: 6,
    borderBottomWidth: 1,
    borderBottomColor: colors.borderLight,
  },
  tocNumber: {
    width: 20,
    fontSize: 9,
    fontWeight: 700,
    color: colors.accent,
  },
  tocLabel: {
    fontSize: 10,
    fontWeight: 500,
    color: colors.primary,
    flex: 1,
  },
  tocPage: {
    fontSize: 9,
    fontWeight: 600,
    color: colors.muted,
  },

  // Confidence
  confidenceBadge: {
    fontSize: 8,
    fontWeight: 600,
    paddingVertical: 2,
    paddingHorizontal: 6,
    borderRadius: 3,
    borderWidth: 1,
  },
  confidenceHigh:   { color: colors.success, borderColor: colors.success },
  confidenceMedium: { color: colors.warning, borderColor: colors.warning },
  confidenceLow:    { color: colors.danger, borderColor: colors.danger },

  // References
  referenceItem: {
    display: 'flex',
    flexDirection: 'row',
    alignItems: 'baseline',
    gap: 8,
    paddingVertical: 4,
    borderBottomWidth: 1,
    borderBottomColor: colors.borderLight,
  },
  referenceNumber: {
    fontSize: 8,
    fontWeight: 700,
    color: colors.accent,
    width: 24,
    fontFamily: 'Inter',
  },
  referenceText: {
    fontSize: 9,
    lineHeight: 1.5,
    color: colors.secondary,
    flex: 1,
  },
  referenceBadge: {
    fontSize: 7,
    fontWeight: 500,
    letterSpacing: 0.3,
    color: colors.info,
    paddingVertical: 1,
    paddingHorizontal: 5,
    borderRadius: 2,
    borderWidth: 1,
    borderColor: colors.info,
  },

  // Methodology
  methodologyText: {
    fontSize: 9,
    lineHeight: 1.6,
    color: colors.secondary,
    marginBottom: 10,
  },
  disclaimerText: {
    fontSize: 7,
    lineHeight: 1.5,
    color: colors.faint,
    fontStyle: 'italic',
    marginTop: 16,
    paddingTop: 8,
    borderTopWidth: 1,
    borderTopColor: colors.borderLight,
  },

  // Sub-headings in rich text
  subHeading: {
    fontFamily: 'LibreBaskerville',
    fontSize: 12,
    fontWeight: 700,
    color: colors.primary,
    marginTop: 12,
    marginBottom: 6,
  },
  subHeadingSmall: {
    fontSize: 10,
    fontWeight: 600,
    color: colors.muted,
    textTransform: 'uppercase',
    letterSpacing: 0.5,
    marginTop: 10,
    marginBottom: 4,
  },
})
