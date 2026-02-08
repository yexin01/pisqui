import { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { getAnalysisTypes, uploadDocument, submitText, runAnalysis } from '../services/api'
import AnalysisIcon from '../components/AnalysisIcon'
import ScrollReveal from '../components/ScrollReveal'
import { Upload, FileText, CheckCircle, AlertCircle, Loader, ArrowLeft, Sparkles, X } from 'lucide-react'
import EditableDataForm from '../components/EditableDataForm'
import '../styles/AnalysisForm.css'
import '../styles/AnalysisForm-theme-overrides.css'
import '../styles/EditableDataForm.css'
import '../styles/ScrollReveal.css'


// =========================================================================
// Demo document manifest — realistic files in public/demo/market_entry/
// =========================================================================

const DEMO_DOCUMENTS = [
  { file: '01_company_brief.md', label: 'Company Brief', pages: '~4 pages' },
  { file: '02_target_market_research.md', label: 'Target Market Research', pages: '~6 pages' },
  { file: '03_competitive_intelligence.md', label: 'Competitive Intelligence Report', pages: '~5 pages' },
  { file: '04_product_and_service_specifications.md', label: 'Product & Service Specifications', pages: '~4 pages' },
  { file: '05_financial_plan_and_budget.md', label: 'Financial Plan & Budget', pages: '~5 pages' },
  { file: '06_regulatory_and_legal_memo.md', label: 'Regulatory & Legal Memo', pages: '~5 pages' },
  { file: '07_partnership_strategy.md', label: 'Partnership & Channel Strategy', pages: '~4 pages' },
]


const ACCEPTED_EXTENSIONS = ['.pdf', '.md', '.markdown', '.txt', '.text']
const ACCEPTED_MIME_TYPES = ['application/pdf', 'application/x-pdf', 'text/plain', 'text/markdown', 'text/x-markdown']

const isAcceptedFile = (f) => {
  if (!f) return false
  const ext = (f.name || '').toLowerCase().match(/\.\w+$/)?.[0]
  return ACCEPTED_MIME_TYPES.includes(f.type) || ACCEPTED_EXTENSIONS.includes(ext)
}

const isPdfFile = (f) => {
  if (!f) return false
  const ext = (f.name || '').toLowerCase()
  return ext.endsWith('.pdf') || f.type === 'application/pdf' || f.type === 'application/x-pdf'
}

const readFileAsText = (f) => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(reader.result)
    reader.onerror = () => reject(new Error('Failed to read file'))
    reader.readAsText(f)
  })
}

const formatFileSize = (bytes) => {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`
}


/**
 * Analysis input page with dual input modes - Apple-inspired design
 */
function AnalysisForm() {
  const { analysisType } = useParams()
  const navigate = useNavigate()

  const [typeInfo, setTypeInfo] = useState(null)
  const [inputMode, setInputMode] = useState('upload')
  const [files, setFiles] = useState([])
  const [textContent, setTextContent] = useState('')
  const [dragging, setDragging] = useState(false)
  const [processing, setProcessing] = useState(false)
  const [extractedData, setExtractedData] = useState(null)
  const [documentId, setDocumentId] = useState(null)
  const [error, setError] = useState(null)
  const [step, setStep] = useState('input')

  const [filling, setFilling] = useState(false)
  const fileInputRef = useRef(null)

  useEffect(() => {
    async function fetchTypeInfo() {
      try {
        const types = await getAnalysisTypes()
        const info = types.find(t => t.id === analysisType)
        if (info) {
          setTypeInfo(info)
        }
      } catch (err) {
        console.error('Failed to load analysis type:', err)
      }
    }
    fetchTypeInfo()
  }, [analysisType])

  const handleDragOver = (e) => {
    e.preventDefault()
    setDragging(true)
  }

  const handleDragLeave = (e) => {
    e.preventDefault()
    setDragging(false)
  }

  const addFiles = (newFiles) => {
    const accepted = []
    const rejected = []
    for (const f of newFiles) {
      if (isAcceptedFile(f)) {
        // Avoid duplicates by name+size
        if (!files.some(existing => existing.name === f.name && existing.size === f.size)) {
          accepted.push(f)
        }
      } else {
        rejected.push(f.name)
      }
    }
    if (accepted.length > 0) {
      setFiles(prev => [...prev, ...accepted])
      setError(null)
    }
    if (rejected.length > 0) {
      setError(`Unsupported file(s): ${rejected.join(', ')}. Use PDF, Markdown (.md), or text (.txt).`)
    }
  }

  const removeFile = (index) => {
    setFiles(prev => prev.filter((_, i) => i !== index))
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setDragging(false)
    addFiles(Array.from(e.dataTransfer.files))
  }

  const handleFileSelect = (e) => {
    addFiles(Array.from(e.target.files))
    // Reset input value so re-selecting the same file works
    e.target.value = ''
  }

  const handleExtract = async () => {
    setProcessing(true)
    setError(null)
    setStep('extracting')

    try {
      let result

      if (inputMode === 'upload' && files.length > 0) {
        // Separate PDFs from text files
        const pdfFiles = files.filter(isPdfFile)
        const textFiles = files.filter(f => !isPdfFile(f))

        // Read all text-based files
        const textParts = []
        for (const f of textFiles) {
          const content = await readFileAsText(f)
          textParts.push(`--- SOURCE: ${f.name} ---\n\n${content}`)
        }

        if (pdfFiles.length > 0 && textParts.length === 0) {
          // Only PDFs — upload the first one (backend extracts text)
          result = await uploadDocument(pdfFiles[0], analysisType)
          // If more PDFs, extract their text via additional uploads and merge
          // For now, warn if multiple PDFs
          if (pdfFiles.length > 1) {
            console.warn('Multiple PDF uploads: only the first PDF is used for extraction.')
          }
        } else if (textParts.length > 0 && pdfFiles.length === 0) {
          // Only text files — combine and submit
          const combined = textParts.join('\n\n')
          result = await submitText(combined, analysisType)
        } else {
          // Mixed: combine text files, upload first PDF, merge
          // Upload PDF first to get document_id
          const pdfResult = await uploadDocument(pdfFiles[0], analysisType)
          // Also submit combined text
          const combined = textParts.join('\n\n')
          const textResult = await submitText(combined, analysisType)
          // Merge extracted data: text result as base, overlay with PDF fields if present
          result = {
            document_id: pdfResult.document_id,
            extracted_data: { ...textResult.extracted_data, ...pdfResult.extracted_data },
          }
        }
      } else if (inputMode === 'text' && textContent.trim()) {
        result = await submitText(textContent, analysisType)
      } else {
        throw new Error('Please provide content to analyze')
      }

      setDocumentId(result.document_id)
      setExtractedData(result.extracted_data)
      setStep('review')
    } catch (err) {
      setError(err.message || 'Extraction failed')
      setStep('input')
    } finally {
      setProcessing(false)
    }
  }

  const handleRunAnalysis = async () => {
    setProcessing(true)
    setError(null)
    setStep('analyzing')

    try {
      const result = await runAnalysis(analysisType, extractedData, documentId)
      navigate(`/report/${result.analysis_id}`)
    } catch (err) {
      setError(err.message || 'Analysis failed')
      setStep('review')
    } finally {
      setProcessing(false)
    }
  }

  const handleReset = () => {
    setFiles([])
    setTextContent('')
    setExtractedData(null)
    setDocumentId(null)
    setError(null)
    setStep('input')
  }

  const handleFillSyntheticText = async () => {
    setFilling(true)
    setError(null)
    try {
      const contents = await Promise.all(
        DEMO_DOCUMENTS.map(async (doc) => {
          const resp = await fetch(`/demo/market_entry/${doc.file}`)
          if (!resp.ok) throw new Error(`Failed to load ${doc.file}`)
          const text = await resp.text()
          return `--- SOURCE: ${doc.label} ---\n\n${text}`
        })
      )
      setTextContent(contents.join('\n\n'))
      setTimeout(() => setFilling(false), 800)
    } catch (err) {
      setError(err.message || 'Failed to load demo data')
      setFilling(false)
    }
  }

  const isSyntheticAvailable = true  // Demo data available for all analysis types

  if (!typeInfo) {
    return (
      <div className="analysis-form-page">
        <div className="processing-state">
          <div className="processing-spinner-container">
            <div className="processing-circle"></div>
            <div className="processing-circle"></div>
          </div>
          <p className="processing-text">Loading</p>
        </div>
      </div>
    )
  }

  // Extracting state
  if (step === 'extracting') {
    return (
      <div className="analysis-form-page">
        <div className="processing-state">
          <div className="processing-spinner-container">
            <div className="processing-circle"></div>
            <div className="processing-circle"></div>
            <div className="processing-circle"></div>
          </div>
          <p className="processing-text">Extracting Data</p>
          <p className="processing-subtext">
            Analyzing {files.length > 1 ? `${files.length} documents` : 'document'} and extracting key information for {typeInfo.name}
          </p>
          <div className="processing-steps">
            <div className="processing-step completed">
              <CheckCircle size={16} /> Received
            </div>
            <div className="processing-step active">
              <Loader size={16} /> Extracting
            </div>
            <div className="processing-step">
              <span>○</span> Ready
            </div>
          </div>
        </div>
      </div>
    )
  }

  // Analyzing state
  if (step === 'analyzing') {
    return (
      <div className="analysis-form-page">
        <div className="processing-state">
          <div className="processing-spinner-container">
            <div className="processing-circle"></div>
            <div className="processing-circle"></div>
            <div className="processing-circle"></div>
          </div>
          <p className="processing-text">Running Analysis</p>
          <p className="processing-subtext">
            Our multi-agent system is analyzing your data from strategic, financial,
            and commercial perspectives. This typically takes 3–6 minutes.
          </p>
          <div className="processing-steps">
            <div className="processing-step completed">
              <CheckCircle size={16} /> Strategy
            </div>
            <div className="processing-step active">
              <Loader size={16} /> Finance
            </div>
            <div className="processing-step">
              <span>○</span> GTM
            </div>
            <div className="processing-step">
              <span>○</span> Synthesis
            </div>
          </div>
        </div>
      </div>
    )
  }

  // Review extracted data
  if (step === 'review') {
    return (
      <div className="analysis-form-page">
        <div className="review-container">
          <ScrollReveal animation="fade-up">
            <button className="analysis-form-back" onClick={handleReset}>
              <ArrowLeft size={18} /> Start Over
            </button>

            <div className="review-header">
              <div className="analysis-form-icon-container">
                <AnalysisIcon icon={typeInfo.icon} size={40} />
              </div>
              <h1 className="analysis-form-title">{typeInfo.name}</h1>
              <p className="analysis-form-description">Review extracted data before analysis</p>
            </div>
          </ScrollReveal>

          {error && (
            <ScrollReveal animation="fade-up" delay={100}>
              <div className="error-alert">
                <AlertCircle size={20} />
                <span>{error}</span>
              </div>
            </ScrollReveal>
          )}

          <ScrollReveal animation="fade-up" delay={200}>
            <EditableDataForm
              data={extractedData}
              onChange={setExtractedData}
            />
          </ScrollReveal>

          <ScrollReveal animation="fade-up" delay={300}>
            <div className="form-actions">
              <button className="btn-secondary-form" onClick={handleReset}>
                Cancel
              </button>
              <button
                className="btn-primary-form"
                onClick={handleRunAnalysis}
                disabled={processing}
              >
                Run Multi-Agent Analysis
              </button>
            </div>
          </ScrollReveal>
        </div>

        {/* Footer */}
        <footer className="landing-footer">
          <div className="footer-content">
            <div className="footer-section">
              <div className="footer-title">
                <img src="/logo_pisqui_nobg.png" alt="Pisqui" className="footer-logo" />
              </div>
              <p>Consulting. Reinvented.</p>
            </div>
            <div className="footer-section">
              <div className="footer-heading">Product</div>
              <Link to="/dashboard">New Analysis</Link>
              <a href="#agents">Agents</a>
              <Link to="/history">Examples</Link>
            </div>
            <div className="footer-section">
              <div className="footer-heading">Analysis</div>
              <span>Market Entry</span>
              <span>Product Launch</span>
              <span>Growth Strategy</span>
            </div>
          </div>
          <div className="footer-bottom">
            <p>Copyright © 2026 Pisqui Inc. All rights reserved.</p>
          </div>
        </footer>
      </div>
    )
  }

  // Input step (default)
  return (
    <div className="analysis-form-page">
      <div className="analysis-form-container">
        <ScrollReveal animation="fade-up">
          <button className="analysis-form-back" onClick={() => navigate('/dashboard')}>
            <ArrowLeft size={18} /> Back to Dashboard
          </button>

          <div className="analysis-form-header">
            <div className="analysis-form-icon-container">
              <AnalysisIcon icon={typeInfo.icon} size={40} />
            </div>
            <h1 className="analysis-form-title">{typeInfo.name}</h1>
            <p className="analysis-form-description">{typeInfo.description}</p>
          </div>
        </ScrollReveal>

        <ScrollReveal animation="fade-up" delay={100}>
          <div className="input-mode-toggle">
            <button
              className={`input-mode-btn ${inputMode === 'upload' ? 'active' : ''}`}
              onClick={() => setInputMode('upload')}
            >
              <Upload size={18} /> Upload Files
            </button>
            <button
              className={`input-mode-btn ${inputMode === 'text' ? 'active' : ''}`}
              onClick={() => setInputMode('text')}
            >
              <FileText size={18} /> Paste Text
            </button>
          </div>
        </ScrollReveal>

        {error && (
          <ScrollReveal animation="fade-up" delay={150}>
            <div className="error-alert">
              <AlertCircle size={20} />
              <span>{error}</span>
            </div>
          </ScrollReveal>
        )}

        {inputMode === 'upload' && (
          <ScrollReveal animation="fade-up" delay={200}>
            <div>
              <input
                type="file"
                ref={fileInputRef}
                onChange={handleFileSelect}
                accept=".pdf,.md,.markdown,.txt,.text"
                multiple
                style={{ display: 'none' }}
              />

              <div
                className={`upload-zone ${dragging ? 'dragging' : ''} ${files.length > 0 ? 'has-file' : ''}`}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                onClick={() => fileInputRef.current?.click()}
              >
                <div className="upload-zone-icon">
                  <Upload size={40} />
                </div>
                <h3>Drop your files here</h3>
                <p>or click to browse — select multiple files at once</p>
              </div>

              {/* File list */}
              {files.length > 0 && (
                <div className="file-list">
                  {files.map((f, i) => (
                    <div key={`${f.name}-${f.size}-${i}`} className="file-list-item">
                      <div className="file-list-icon">
                        {isPdfFile(f) ? (
                          <FileText size={18} style={{ color: '#dc2626' }} />
                        ) : (
                          <FileText size={18} style={{ color: '#2563eb' }} />
                        )}
                      </div>
                      <div className="file-list-info">
                        <span className="file-list-name">{f.name}</span>
                        <span className="file-list-size">{formatFileSize(f.size)}</span>
                      </div>
                      <button
                        className="file-list-remove"
                        onClick={(e) => { e.stopPropagation(); removeFile(i) }}
                        title="Remove file"
                      >
                        <X size={16} />
                      </button>
                    </div>
                  ))}
                  <div className="file-list-summary">
                    {files.length} file{files.length !== 1 ? 's' : ''} selected — {formatFileSize(files.reduce((sum, f) => sum + f.size, 0))} total
                  </div>
                </div>
              )}

              <p className="form-hint">
                Supported: PDF, Markdown (.md), and text (.txt) files — up to 10MB each
              </p>
            </div>
          </ScrollReveal>
        )}

        {inputMode === 'text' && (
          <ScrollReveal animation="fade-up" delay={200}>
            <div className="textarea-container">
              <textarea
                className={`form-textarea ${filling ? 'textarea-filling' : ''}`}
                placeholder="Paste your business information, market research, financial data, or any relevant content here..."
                value={textContent}
                onChange={(e) => setTextContent(e.target.value)}
                rows={12}
              />
              {isSyntheticAvailable && !textContent && !filling && (
                <button
                  className="btn-fill-synthetic"
                  onClick={handleFillSyntheticText}
                  type="button"
                >
                  <Sparkles size={14} />
                  Fill with demo data
                </button>
              )}
              {filling && (
                <div className="btn-fill-synthetic filling">
                  <Loader size={14} className="fill-spinner" />
                  Injecting data...
                </div>
              )}
              <p className="form-hint">
                {textContent.length} characters
              </p>
            </div>
          </ScrollReveal>
        )}

        <ScrollReveal animation="fade-up" delay={300}>
          <div className="form-actions">
            <button
              className="btn-secondary-form"
              onClick={() => navigate('/dashboard')}
            >
              Cancel
            </button>
            <button
              className="btn-primary-form"
              onClick={handleExtract}
              disabled={processing || (inputMode === 'upload' ? files.length === 0 : !textContent.trim())}
            >
              {processing ? 'Processing...' : 'Extract & Preview'}
            </button>
          </div>
        </ScrollReveal>
      </div>

      {/* Footer */}
      <footer className="landing-footer">
        <div className="footer-content">
          <div className="footer-section">
            <div className="footer-title">Pisqui</div>
            <p>Consulting. Reinvented.</p>
          </div>
          <div className="footer-section">
            <div className="footer-heading">Product</div>
            <Link to="/dashboard">New Analysis</Link>
            <a href="#agents">Agents</a>
            <Link to="/history">Examples</Link>
          </div>
          <div className="footer-section">
            <div className="footer-heading">Analysis</div>
            <span>Market Entry</span>
            <span>Product Launch</span>
            <span>Growth Strategy</span>
          </div>
        </div>
        <div className="footer-bottom">
          <p>Copyright © 2026 Pisqui Inc. All rights reserved.</p>
        </div>
      </footer>
    </div>
  )
}

export default AnalysisForm
