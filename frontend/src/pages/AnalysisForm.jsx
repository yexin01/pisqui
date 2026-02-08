import { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { getAnalysisTypes, uploadDocument, submitText, runAnalysis } from '../services/api'
import AnalysisIcon from '../components/AnalysisIcon'
import ScrollReveal from '../components/ScrollReveal'
import { Upload, FileText, CheckCircle, AlertCircle, Loader, ArrowLeft, FlaskConical, Sparkles } from 'lucide-react'
import EditableDataForm from '../components/EditableDataForm'
import '../styles/AnalysisForm.css'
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


/**
 * Analysis input page with dual input modes - Apple-inspired design
 */
function AnalysisForm() {
  const { analysisType } = useParams()
  const navigate = useNavigate()

  const [typeInfo, setTypeInfo] = useState(null)
  const [inputMode, setInputMode] = useState('upload')
  const [file, setFile] = useState(null)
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

  const handleDrop = (e) => {
    e.preventDefault()
    setDragging(false)

    const droppedFile = e.dataTransfer.files[0]
    if (droppedFile && droppedFile.type === 'application/pdf') {
      setFile(droppedFile)
      setError(null)
    } else {
      setError('Please upload a PDF file')
    }
  }

  const handleFileSelect = (e) => {
    const selectedFile = e.target.files[0]
    if (selectedFile) {
      setFile(selectedFile)
      setError(null)
    }
  }

  const handleExtract = async () => {
    setProcessing(true)
    setError(null)
    setStep('extracting')

    try {
      let result
      if (inputMode === 'upload' && file) {
        result = await uploadDocument(file, analysisType)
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
    setFile(null)
    setTextContent('')
    setExtractedData(null)
    setDocumentId(null)
    setError(null)
    setStep('input')
  }

  const handleUseSyntheticData = async () => {
    setProcessing(true)
    setError(null)
    setStep('extracting')
    try {
      // 1. Fetch all demo markdown documents
      const contents = await Promise.all(
        DEMO_DOCUMENTS.map(async (doc) => {
          const resp = await fetch(`/demo/market_entry/${doc.file}`)
          if (!resp.ok) throw new Error(`Failed to load ${doc.file}`)
          const text = await resp.text()
          return `\n\n--- SOURCE: ${doc.label} ---\n\n${text}`
        })
      )
      const combinedText = contents.join('\n')

      // 2. Send through the real extraction pipeline
      const result = await submitText(combinedText, analysisType)

      setDocumentId(result.document_id)
      setExtractedData(result.extracted_data)
      setStep('review')
    } catch (err) {
      setError(err.message || 'Failed to process demo documents')
      setStep('input')
    } finally {
      setProcessing(false)
    }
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

  const isSyntheticAvailable = analysisType === 'market_entry'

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
            Analyzing document structure and extracting key information for {typeInfo.name}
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
            and commercial perspectives. This typically takes 30-60 seconds.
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
              <div className="footer-title">Pisqui</div>
              <p>Consulting. Reinvented.</p>
            </div>
            <div className="footer-section">
              <div className="footer-heading">Product</div>
              <Link to="/dashboard">Dashboard</Link>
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
              <Upload size={18} /> Upload PDF
            </button>
            <button
              className={`input-mode-btn ${inputMode === 'text' ? 'active' : ''}`}
              onClick={() => setInputMode('text')}
            >
              <FileText size={18} /> Paste Text
            </button>
          </div>
        </ScrollReveal>

        {isSyntheticAvailable && (
          <ScrollReveal animation="fade-up" delay={150}>
            <div className="demo-data-compact">
              <button
                className="btn-use-demo-compact"
                onClick={handleUseSyntheticData}
                disabled={processing}
              >
                <FlaskConical size={14} />
                {processing ? 'Loading...' : 'Load demo dataset (Kvalio B.V. → Sweden)'}
              </button>
            </div>
          </ScrollReveal>
        )}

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
                accept=".pdf"
                style={{ display: 'none' }}
              />

              <div
                className={`upload-zone ${dragging ? 'dragging' : ''} ${file ? 'has-file' : ''}`}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                onClick={() => fileInputRef.current?.click()}
              >
                {file ? (
                  <>
                    <div className="upload-zone-icon">
                      <CheckCircle size={48} />
                    </div>
                    <h3>{file.name}</h3>
                    <p>{(file.size / 1024 / 1024).toFixed(2)} MB</p>
                  </>
                ) : (
                  <>
                    <div className="upload-zone-icon">
                      <Upload size={48} />
                    </div>
                    <h3>Drop your PDF here</h3>
                    <p>or click to browse files</p>
                  </>
                )}
              </div>

              <p className="form-hint">
                Supported: PDF files up to 10MB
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
              disabled={processing || (inputMode === 'upload' ? !file : !textContent.trim())}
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
            <Link to="/dashboard">Dashboard</Link>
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
