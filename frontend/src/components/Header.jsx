import { Link, useLocation } from 'react-router-dom'
import '../styles/Header.css'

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
      <Link to="/" className="nav-logo">Pisqui</Link>
      <div className="nav-links">
        <Link to="/dashboard" className={isActive('/dashboard') ? 'active' : ''}>
          Dashboard
        </Link>
        <Link to="/history" className={isActive('/history') ? 'active' : ''}>
          History
        </Link>
        <Link to="/dashboard" className="nav-cta">
          New Analysis
        </Link>
      </div>
    </nav>
  )
}

export default Header
