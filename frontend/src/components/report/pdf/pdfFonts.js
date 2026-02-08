import { Font } from '@react-pdf/renderer'

/**
 * Register fonts for PDF rendering.
 * Uses Google Fonts CDN for web-safe font loading.
 */
export function registerFonts() {
  // Inter — sans-serif body font
  Font.register({
    family: 'Inter',
    fonts: [
      { src: 'https://fonts.gstatic.com/s/inter/v18/UcCO3FwrK3iLTeHuS_nVMrMxCp50SjIw2boKoduKmMEVuLyfAZ9hjQ.ttf', fontWeight: 400 },
      { src: 'https://fonts.gstatic.com/s/inter/v18/UcCO3FwrK3iLTeHuS_nVMrMxCp50SjIw2boKoduKmMEVuI6fAZ9hjQ.ttf', fontWeight: 500 },
      { src: 'https://fonts.gstatic.com/s/inter/v18/UcCO3FwrK3iLTeHuS_nVMrMxCp50SjIw2boKoduKmMEVuGKYAZ9hjQ.ttf', fontWeight: 600 },
      { src: 'https://fonts.gstatic.com/s/inter/v18/UcCO3FwrK3iLTeHuS_nVMrMxCp50SjIw2boKoduKmMEVuFuYAZ9hjQ.ttf', fontWeight: 700 },
      { src: 'https://fonts.gstatic.com/s/inter/v18/UcCO3FwrK3iLTeHuS_nVMrMxCp50SjIw2boKoduKmMEVuDyYAZ9hjQ.ttf', fontWeight: 800 },
    ],
  })

  // Libre Baskerville — serif heading font
  Font.register({
    family: 'LibreBaskerville',
    fonts: [
      { src: 'https://fonts.gstatic.com/s/librebaskerville/v16/kmKnZrc3Hgbbcjq75U4uslyuy4kqwN_Y4A.ttf', fontWeight: 400 },
      { src: 'https://fonts.gstatic.com/s/librebaskerville/v16/kmKiZrc3Hgbbcjq75U4uslyuy4kqwNjY5FIftB2v.ttf', fontWeight: 700 },
      { src: 'https://fonts.gstatic.com/s/librebaskerville/v16/kmKhZrc3Hgbbcjq75U4uslyuy4kqwNjRAKx-I5g.ttf', fontStyle: 'italic', fontWeight: 400 },
    ],
  })

  // Hyphenation callback for better text flow
  Font.registerHyphenationCallback((word) => [word])
}
