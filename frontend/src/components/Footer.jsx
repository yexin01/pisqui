import { Link } from 'react-router-dom'
import '../styles/Footer.css'

/**
 * Shared footer component for consistent branding across all pages
 */
function Footer() {
  const currentYear = new Date().getFullYear()

  return (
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
          <Link to="/how-it-works">How it Works</Link>
          <Link to="/history">Examples</Link>
        </div>

        <div className="footer-section">
          <div className="footer-heading">Analysis</div>
          <span>Strategic Assessment</span>
          <span>Market Entry</span>
          <span>Pricing & Packaging</span>
        </div>
      </div>

      <div className="footer-bottom">
        <p>Copyright © {currentYear} Pisqui Inc. All rights reserved.</p>
      </div>
    </footer>
  )
}

export default Footer
