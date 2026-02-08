import { useContext } from 'react'
import { ReportThemeContext } from './ThemeProvider'

export function useReportTheme() {
  return useContext(ReportThemeContext)
}
