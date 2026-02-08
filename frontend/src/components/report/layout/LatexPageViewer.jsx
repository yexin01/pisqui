import { useState, useEffect, useRef, useCallback } from 'react'
import { ChevronLeft, ChevronRight, Download, Moon, Sun } from 'lucide-react'
import './LatexPageViewer.css'

/**
 * LatexPageViewer — A4 paginated document viewer with:
 * - Page-turn animations (slide + perspective)
 * - Swipe gesture support (touch + mouse drag)
 * - Keyboard navigation (arrow keys)
 * - Running header & footer with page numbers
 * - LaTeX-style typography context
 */
export function LatexPageViewer({
  pages,
  companyName = '',
  reportTitle = '',
  theme = 'light',
  onToggleTheme,
  onExportPDF,
  pdfLoading = false,
}) {
  const [currentPage, setCurrentPage] = useState(0)
  const [animDirection, setAnimDirection] = useState(null) // 'left' | 'right' | null
  const [isAnimating, setIsAnimating] = useState(false)
  const viewerRef = useRef(null)
  const touchStartRef = useRef({ x: 0, y: 0 })
  const touchDeltaRef = useRef(0)
  const isDraggingRef = useRef(false)
  const totalPages = pages.length

  // Navigate to a specific page with animation
  const goToPage = useCallback((targetPage, direction) => {
    if (isAnimating || targetPage < 0 || targetPage >= totalPages) return
    if (targetPage === currentPage) return

    const dir = direction || (targetPage > currentPage ? 'left' : 'right')
    setAnimDirection(dir)
    setIsAnimating(true)

    // After animation completes, update page
    setTimeout(() => {
      setCurrentPage(targetPage)
      setAnimDirection(null)
      setIsAnimating(false)
    }, 480)
  }, [currentPage, totalPages, isAnimating])

  const nextPage = useCallback(() => {
    if (currentPage < totalPages - 1) {
      goToPage(currentPage + 1, 'left')
    }
  }, [currentPage, totalPages, goToPage])

  const prevPage = useCallback(() => {
    if (currentPage > 0) {
      goToPage(currentPage - 1, 'right')
    }
  }, [currentPage, goToPage])

  // Keyboard navigation
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {
        e.preventDefault()
        nextPage()
      } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {
        e.preventDefault()
        prevPage()
      } else if (e.key === 'Home') {
        e.preventDefault()
        goToPage(0, 'right')
      } else if (e.key === 'End') {
        e.preventDefault()
        goToPage(totalPages - 1, 'left')
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [nextPage, prevPage, goToPage, totalPages])

  // Touch/swipe support
  const handleTouchStart = useCallback((e) => {
    if (isAnimating) return
    const touch = e.touches[0]
    touchStartRef.current = { x: touch.clientX, y: touch.clientY }
    touchDeltaRef.current = 0
    isDraggingRef.current = true
  }, [isAnimating])

  const handleTouchMove = useCallback((e) => {
    if (!isDraggingRef.current) return
    const touch = e.touches[0]
    const deltaX = touch.clientX - touchStartRef.current.x
    const deltaY = touch.clientY - touchStartRef.current.y

    // If vertical scroll is dominant, don't interfere
    if (Math.abs(deltaY) > Math.abs(deltaX) * 1.5) {
      isDraggingRef.current = false
      return
    }

    touchDeltaRef.current = deltaX

    // Apply live drag feedback
    const pageEl = viewerRef.current?.querySelector('.latex-page-current')
    if (pageEl) {
      const progress = Math.min(Math.abs(deltaX) / 200, 1)
      const translate = deltaX * 0.3
      const rotate = deltaX * 0.01
      pageEl.style.transform = `translateX(${translate}px) rotateY(${rotate}deg)`
      pageEl.style.opacity = 1 - progress * 0.15
    }
  }, [])

  const handleTouchEnd = useCallback(() => {
    if (!isDraggingRef.current) return
    isDraggingRef.current = false

    // Reset live drag styles
    const pageEl = viewerRef.current?.querySelector('.latex-page-current')
    if (pageEl) {
      pageEl.style.transform = ''
      pageEl.style.opacity = ''
    }

    const delta = touchDeltaRef.current
    const threshold = 60

    if (delta < -threshold) {
      nextPage()
    } else if (delta > threshold) {
      prevPage()
    }
  }, [nextPage, prevPage])

  // Mouse drag support (desktop)
  const mouseStartRef = useRef(null)

  const handleMouseDown = useCallback((e) => {
    if (isAnimating) return
    // Only handle left mouse button on the page area, not buttons
    if (e.button !== 0 || e.target.closest('button')) return
    mouseStartRef.current = { x: e.clientX, y: e.clientY }
    touchDeltaRef.current = 0
    isDraggingRef.current = true
    e.preventDefault()
  }, [isAnimating])

  const handleMouseMove = useCallback((e) => {
    if (!isDraggingRef.current || !mouseStartRef.current) return
    const deltaX = e.clientX - mouseStartRef.current.x
    touchDeltaRef.current = deltaX

    const pageEl = viewerRef.current?.querySelector('.latex-page-current')
    if (pageEl) {
      const progress = Math.min(Math.abs(deltaX) / 200, 1)
      const translate = deltaX * 0.3
      const rotate = deltaX * 0.008
      pageEl.style.transform = `translateX(${translate}px) rotateY(${rotate}deg)`
      pageEl.style.opacity = 1 - progress * 0.1
    }
  }, [])

  const handleMouseUp = useCallback(() => {
    if (!isDraggingRef.current) return
    isDraggingRef.current = false
    mouseStartRef.current = null

    const pageEl = viewerRef.current?.querySelector('.latex-page-current')
    if (pageEl) {
      pageEl.style.transform = ''
      pageEl.style.opacity = ''
    }

    const delta = touchDeltaRef.current
    const threshold = 60

    if (delta < -threshold) {
      nextPage()
    } else if (delta > threshold) {
      prevPage()
    }
  }, [nextPage, prevPage])

  useEffect(() => {
    window.addEventListener('mouseup', handleMouseUp)
    window.addEventListener('mousemove', handleMouseMove)
    return () => {
      window.removeEventListener('mouseup', handleMouseUp)
      window.removeEventListener('mousemove', handleMouseMove)
    }
  }, [handleMouseUp, handleMouseMove])

  // Determine animation class
  const getPageClass = () => {
    if (!animDirection) return 'latex-page-current'
    return animDirection === 'left'
      ? 'latex-page-current latex-page-exit-left'
      : 'latex-page-current latex-page-exit-right'
  }

  // Get the page to display during animation (show next page underneath)
  const getIncomingPage = () => {
    if (!animDirection) return null
    const targetIdx = animDirection === 'left' ? currentPage + 1 : currentPage - 1
    if (targetIdx < 0 || targetIdx >= totalPages) return null
    return targetIdx
  }

  const incomingIdx = getIncomingPage()

  return (
    <div className="latex-viewer" ref={viewerRef}>
      {/* Top toolbar */}
      <div className="latex-toolbar">
        <div className="latex-toolbar-left">
          <span className="latex-toolbar-title">{reportTitle}</span>
        </div>
        <div className="latex-toolbar-center">
          <button
            className="latex-nav-btn"
            onClick={prevPage}
            disabled={currentPage === 0 || isAnimating}
            aria-label="Previous page"
          >
            <ChevronLeft size={18} />
          </button>
          <span className="latex-page-indicator">
            {currentPage + 1} / {totalPages}
          </span>
          <button
            className="latex-nav-btn"
            onClick={nextPage}
            disabled={currentPage === totalPages - 1 || isAnimating}
            aria-label="Next page"
          >
            <ChevronRight size={18} />
          </button>
        </div>
        <div className="latex-toolbar-right">
          {onToggleTheme && (
            <button className="latex-toolbar-btn" onClick={onToggleTheme} title="Toggle theme">
              {theme === 'light' ? <Moon size={15} /> : <Sun size={15} />}
            </button>
          )}
          {onExportPDF && (
            <button
              className="latex-toolbar-btn latex-toolbar-btn--accent"
              onClick={onExportPDF}
              disabled={pdfLoading}
            >
              <Download size={14} />
              {pdfLoading ? 'Generating...' : 'Export PDF'}
            </button>
          )}
        </div>
      </div>

      {/* Page viewport */}
      <div
        className="latex-viewport"
        onTouchStart={handleTouchStart}
        onTouchMove={handleTouchMove}
        onTouchEnd={handleTouchEnd}
        onMouseDown={handleMouseDown}
      >
        {/* Side navigation arrows (large, on the sides) */}
        <button
          className="latex-side-nav latex-side-nav--left"
          onClick={prevPage}
          disabled={currentPage === 0 || isAnimating}
          aria-label="Previous page"
        >
          <ChevronLeft size={28} />
        </button>
        <button
          className="latex-side-nav latex-side-nav--right"
          onClick={nextPage}
          disabled={currentPage === totalPages - 1 || isAnimating}
          aria-label="Next page"
        >
          <ChevronRight size={28} />
        </button>

        {/* Page stage — perspective container */}
        <div className="latex-page-stage">
          {/* Incoming page (beneath) */}
          {incomingIdx !== null && (
            <div
              className={`latex-a4-page latex-page-incoming ${
                animDirection === 'left' ? 'latex-page-enter-right' : 'latex-page-enter-left'
              }`}
            >
              <div className="latex-page-inner">
                {/* Running header */}
                <div className="latex-running-header">
                  <span className="latex-running-left">{companyName}</span>
                  <span className="latex-running-right">{reportTitle}</span>
                </div>
                <div className="latex-page-body">
                  {pages[incomingIdx]}
                </div>
                {/* Page footer */}
                <div className="latex-page-number">
                  <span className="latex-footer-rule" />
                  <span className="latex-footer-text">
                    {incomingIdx === 0 ? '' : `— ${incomingIdx + 1} —`}
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* Current page (on top) */}
          <div className={`latex-a4-page ${getPageClass()}`}>
            <div className="latex-page-inner">
              {/* Running header */}
              <div className="latex-running-header">
                <span className="latex-running-left">{companyName}</span>
                <span className="latex-running-right">{reportTitle}</span>
              </div>
              <div className="latex-page-body">
                {pages[currentPage]}
              </div>
              {/* Page footer */}
              <div className="latex-page-number">
                <span className="latex-footer-rule" />
                <span className="latex-footer-text">
                  {currentPage === 0 ? '' : `— ${currentPage + 1} —`}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom page dots */}
      <div className="latex-page-dots">
        {pages.map((_, idx) => (
          <button
            key={idx}
            className={`latex-dot ${idx === currentPage ? 'latex-dot--active' : ''}`}
            onClick={() => goToPage(idx, idx > currentPage ? 'left' : 'right')}
            aria-label={`Go to page ${idx + 1}`}
          />
        ))}
      </div>

      {/* Swipe hint (shows briefly on first view) */}
      <SwipeHint />
    </div>
  )
}

/** Brief swipe instruction shown on first load */
function SwipeHint() {
  const [visible, setVisible] = useState(true)

  useEffect(() => {
    const timer = setTimeout(() => setVisible(false), 4000)
    return () => clearTimeout(timer)
  }, [])

  if (!visible) return null

  return (
    <div className="latex-swipe-hint">
      <span className="latex-swipe-hint-arrow">←</span>
      <span>Swipe or use arrow keys to navigate</span>
      <span className="latex-swipe-hint-arrow">→</span>
    </div>
  )
}
