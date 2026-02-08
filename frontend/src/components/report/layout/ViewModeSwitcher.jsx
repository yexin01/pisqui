import { Download, Moon, Sun, ChevronLeft, ChevronRight } from 'lucide-react'
import './ViewModeSwitcher.css'

export function ViewModeSwitcher({
  onExportPDF,
  pdfLoading,
  theme,
  onToggleTheme,
  currentPage,
  totalPages,
  onPageChange,
}) {
  return (
    <div className="rpt-view-switcher">
      <div className="rpt-view-switcher-nav">
        <button
          className="rpt-page-nav-btn"
          onClick={() => onPageChange(currentPage - 1)}
          disabled={currentPage <= 1}
          title="Previous page"
        >
          <ChevronLeft size={16} />
        </button>
        <span className="rpt-page-indicator">
          Page {currentPage} of {totalPages}
        </span>
        <button
          className="rpt-page-nav-btn"
          onClick={() => onPageChange(currentPage + 1)}
          disabled={currentPage >= totalPages}
          title="Next page"
        >
          <ChevronRight size={16} />
        </button>
      </div>

      <div className="rpt-view-switcher-actions">
        <button className="rpt-view-theme-btn" onClick={onToggleTheme} title="Toggle theme">
          {theme === 'light' ? <Moon size={16} /> : <Sun size={16} />}
        </button>
        <button
          className="rpt-view-export-btn"
          onClick={onExportPDF}
          disabled={pdfLoading}
        >
          <Download size={14} />
          {pdfLoading ? 'Generating...' : 'Export PDF'}
        </button>
      </div>
    </div>
  )
}
