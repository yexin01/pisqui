import { View, Text } from '@react-pdf/renderer'
import { styles } from './pdfStyles'

/**
 * Parse plain text into PDF-compatible <Text> elements.
 * Mirrors the logic of the web RichText component.
 * Handles: headings, bold, sub-sections, numbered/bullet lists, paragraphs.
 */
export function PDFRichText({ text, isLead = false }) {
  if (!text) return <Text style={styles.paragraph}>No data available.</Text>

  const blocks = text.split(/\n{2,}/)

  return (
    <View>
      {blocks.map((block, bi) => {
        const trimmed = block.trim()
        if (!trimmed) return null

        // Lead paragraph (executive summary first block)
        if (bi === 0 && isLead) {
          return <Text key={bi} style={styles.leadParagraph}>{trimmed}</Text>
        }

        // Detect markdown headings
        const h2Match = trimmed.match(/^##\s+(.+)/)
        if (h2Match) {
          return <Text key={bi} style={styles.subHeading}>{h2Match[1]}</Text>
        }
        const h1Match = trimmed.match(/^#\s+(.+)/)
        if (h1Match) {
          return <Text key={bi} style={styles.subHeading}>{h1Match[1]}</Text>
        }
        const h3Match = trimmed.match(/^###\s+(.+)/)
        if (h3Match) {
          return <Text key={bi} style={styles.subHeadingSmall}>{h3Match[1]}</Text>
        }

        // Detect **bold label** pattern on single line
        const boldLabelMatch = trimmed.match(/^\*\*([^*]+)\*\*[:\s]*(.*)/)
        if (boldLabelMatch && !trimmed.includes('\n')) {
          return (
            <View key={bi} style={{ marginBottom: 6 }}>
              <Text style={{ fontSize: 10, fontWeight: 700, color: '#1a1a2e', marginBottom: 2 }}>
                {boldLabelMatch[1]}
              </Text>
              {boldLabelMatch[2] && (
                <Text style={styles.paragraph}>{boldLabelMatch[2]}</Text>
              )}
            </View>
          )
        }

        // Detect numbered list
        const numberedLines = trimmed.split('\n').filter(l => /^\d+[\.\)]\s/.test(l.trim()))
        if (numberedLines.length >= 2) {
          return (
            <View key={bi} style={{ marginBottom: 12 }}>
              {trimmed.split('\n').map((line, li) => {
                const match = line.trim().match(/^(\d+)[\.\)]\s*(.+)/)
                if (match) {
                  const parts = match[2].split(' | ')
                  // Strip ** bold markers
                  const cleanText = parts[0].replace(/\*\*/g, '')
                  return (
                    <View key={li} style={styles.listItem}>
                      <Text style={styles.listNumber}>{match[1]}.</Text>
                      <Text style={styles.listText}>
                        {cleanText}
                        {parts.length > 1 && ` — ${parts.slice(1).join(' | ')}`}
                      </Text>
                    </View>
                  )
                }
                if (line.trim()) {
                  return <Text key={li} style={styles.paragraph}>{line.trim()}</Text>
                }
                return null
              })}
            </View>
          )
        }

        // Detect bullet list
        const bulletLines = trimmed.split('\n').filter(l => /^[-*•]\s/.test(l.trim()))
        if (bulletLines.length >= 2) {
          return (
            <View key={bi} style={{ marginBottom: 12 }}>
              {trimmed.split('\n').map((line, li) => {
                const match = line.trim().match(/^[-*•]\s*(.+)/)
                if (match) {
                  // Strip ** bold markers
                  const cleanText = match[1].replace(/\*\*/g, '')
                  return (
                    <View key={li} style={styles.listItem}>
                      <View style={styles.bulletDot} />
                      <Text style={styles.listText}>{cleanText}</Text>
                    </View>
                  )
                }
                if (line.trim()) {
                  return <Text key={li} style={styles.paragraph}>{line.trim()}</Text>
                }
                return null
              })}
            </View>
          )
        }

        // Regular paragraph — strip inline markers
        const cleanText = trimmed.replace(/\*\*/g, '').replace(/\[\d+\]/g, '')
        return <Text key={bi} style={styles.paragraph}>{cleanText}</Text>
      })}
    </View>
  )
}
