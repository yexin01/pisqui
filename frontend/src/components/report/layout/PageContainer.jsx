import './PageContainer.css'

export function PageContainer({ pageNumber, companyName, totalPages, children }) {
  return (
    <div className="rpt-page">
      <div className="rpt-page-content">
        {children}
      </div>
      <div className="rpt-page-footer">
        {companyName && <span className="rpt-page-footer-company">{companyName}</span>}
        <span className="rpt-page-footer-branding">PISQUI Strategic Intelligence</span>
        {pageNumber && (
          <span className="rpt-page-footer-number">
            {pageNumber}{totalPages ? ` / ${totalPages}` : ''}
          </span>
        )}
      </div>
    </div>
  )
}
