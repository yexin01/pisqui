import { pdf } from '@react-pdf/renderer'
import { createElement } from 'react'
import { registerFonts } from './pdfFonts'
import { PDFDocument } from './PDFDocument'

let fontsRegistered = false

/**
 * Generate a PDF blob from report data and trigger browser download.
 */
export async function generatePDF({ reportData, metadata, sections, references = [] }) {
  // Register fonts once
  if (!fontsRegistered) {
    registerFonts()
    fontsRegistered = true
  }

  // Render PDF to blob
  const doc = createElement(PDFDocument, { reportData, metadata, sections, references })
  const blob = await pdf(doc).toBlob()

  // Trigger download
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${(metadata.companyName || 'report').replace(/\s+/g, '-').toLowerCase()}-${metadata.analysisTypeName ? metadata.analysisTypeName.replace(/\s+/g, '-').toLowerCase() : 'analysis'}.pdf`
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}
