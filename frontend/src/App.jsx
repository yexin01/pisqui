import { Routes, Route, useLocation } from 'react-router-dom'
import { Component, useEffect } from 'react'
import Header from './components/Header'
import Landing from './pages/Landing'
import HowItWorks from './pages/HowItWorks'
import Comparison from './pages/Comparison'
import Dashboard from './pages/Dashboard'
import AnalysisForm from './pages/AnalysisForm'
import ReportView from './pages/ReportView'
import History from './pages/History'
import Investors from './pages/Investors'

/**
 * Error Boundary - catches unhandled JS errors and shows a recovery UI.
 */
class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error }
  }

  componentDidCatch(error, errorInfo) {
    console.error('ErrorBoundary caught:', error, errorInfo)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{ 
          display: 'flex', flexDirection: 'column', alignItems: 'center', 
          justifyContent: 'center', minHeight: '60vh', padding: '2rem',
          textAlign: 'center' 
        }}>
          <h2 style={{ color: 'var(--color-gray-800)', marginBottom: '1rem' }}>
            Something went wrong
          </h2>
          <p style={{ color: 'var(--color-gray-500)', marginBottom: '1.5rem', maxWidth: '400px' }}>
            An unexpected error occurred. Please try refreshing the page.
          </p>
          <button 
            className="btn btn-primary"
            onClick={() => { this.setState({ hasError: false, error: null }); window.location.href = '/dashboard'; }}
          >
            Start new analysis
          </button>
        </div>
      )
    }
    return this.props.children
  }
}

function NotFound() {
  return (
    <div style={{ 
      display: 'flex', flexDirection: 'column', alignItems: 'center', 
      justifyContent: 'center', minHeight: '60vh', textAlign: 'center' 
    }}>
      <h2 style={{ fontSize: '3rem', color: 'var(--color-gray-300)', marginBottom: '0.5rem' }}>404</h2>
      <p style={{ color: 'var(--color-gray-500)', marginBottom: '1.5rem' }}>Page not found</p>
      <a href="/dashboard" className="btn btn-primary">Start new analysis</a>
    </div>
  )
}

/** Scroll to top on route change */
function ScrollToTop() {
  const { pathname } = useLocation()
  useEffect(() => { window.scrollTo(0, 0) }, [pathname])
  return null
}

/**
 * PISQUI - Multi-Agent Strategic Decision Platform
 */
function App() {
  const location = useLocation()
  const showHeader = location.pathname !== '/history'

  return (
    <ErrorBoundary>
      <ScrollToTop />
      {showHeader && <Header />}
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/how-it-works" element={<HowItWorks />} />
        <Route path="/comparison" element={<Comparison />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/analysis/:analysisType" element={<AnalysisForm />} />
        <Route path="/report/:analysisId" element={<ReportView />} />
        <Route path="/investors" element={<Investors />} />
        <Route path="/history" element={<History />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </ErrorBoundary>
  )
}

export default App
