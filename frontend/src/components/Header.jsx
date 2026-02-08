import { Link, useLocation } from 'react-router-dom'
import ThemeToggle from './ThemeToggle'
import '../styles/Header.css'
import '../styles/Header-theme-overrides.css'

/**
 * Navigation matching landing page - Apple-inspired minimal design
 */
function Header() {
  const location = useLocation()

  const isActive = (path) => {
    if (path === '/dashboard') {
      return location.pathname === '/dashboard' || location.pathname.startsWith('/analysis') || location.pathname.startsWith('/processing') || location.pathname.startsWith('/report')
    }
    return location.pathname.startsWith(path)
  }

  return (
    <nav className="landing-nav">
      <Link to="/" className="nav-logo">
        <div className="nav-brand">
          <img src="/logo_pisqui_nobg.png" alt="Pisqui" />
          <div className="nav-brand-text">
            <span className="brand-name">Pisqui</span>
            <span className="brand-slogan">Consulting. Reinvented.</span>
          </div>
        </div>
      </Link>
      <div className="nav-links">
        <Link to="/how-it-works" className={isActive('/how-it-works') ? 'active' : ''}>
          How it works
        </Link>
        <Link to="/comparison" className={isActive('/comparison') ? 'active' : ''}>
          Comparison
        </Link>
        <Link to="/investors" className={isActive('/investors') ? 'active' : ''}>
          Investors
        </Link>
        {/* Show History when viewing dashboard or analysis pages */}
        {(location.pathname.startsWith('/dashboard') || location.pathname.startsWith('/analysis') || location.pathname.startsWith('/report')) && (
          <Link to="/history" className={isActive('/history') ? 'active' : ''}>
            History
          </Link>
        )}
        <Link to="/dashboard" className="nav-cta">
          New Analysis
        </Link>
        <ThemeToggle />
      </div>
    </nav>
  )
}

export default Header
