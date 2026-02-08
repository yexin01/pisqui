/**
 * Recharts theme config — resolves CSS custom properties at runtime.
 */
export function getChartTheme() {
  const style = getComputedStyle(document.documentElement)
  const get = (prop) => style.getPropertyValue(prop).trim() || undefined

  return {
    colors: [
      get('--rpt-chart-1') || '#2563eb',
      get('--rpt-chart-2') || '#059669',
      get('--rpt-chart-3') || '#d97706',
      get('--rpt-chart-4') || '#7c3aed',
      get('--rpt-chart-5') || '#dc2626',
    ],
    gridStroke: get('--rpt-chart-grid') || '#e2e5e9',
    tickColor: get('--rpt-text-muted') || '#718096',
    labelColor: get('--rpt-text-secondary') || '#4a5568',
    primaryText: get('--rpt-text-primary') || '#1a1a2e',
    bgColor: 'transparent',
  }
}
