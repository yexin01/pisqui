import './KeyTakeaway.css'

const VARIANT_ICONS = {
  info: '\u2139\uFE0F',
  success: '\u2705',
  warning: '\u26A0\uFE0F',
  danger: '\u274C',
}

export function KeyTakeaway({ title, children, variant = 'info' }) {
  return (
    <div className={`rpt-takeaway rpt-takeaway--${variant}`}>
      {title && <div className="rpt-takeaway-title">{title}</div>}
      <div className="rpt-takeaway-content">{children}</div>
    </div>
  )
}
