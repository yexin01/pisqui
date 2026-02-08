import { createContext, useState, useEffect } from 'react'

export const ReportThemeContext = createContext({
  theme: 'light',
  toggleTheme: () => {},
})

export function ReportThemeProvider({ children, defaultTheme = 'light' }) {
  const [theme, setTheme] = useState(() => {
    return localStorage.getItem('pisqui-report-theme') || defaultTheme
  })

  useEffect(() => {
    localStorage.setItem('pisqui-report-theme', theme)
  }, [theme])

  const toggleTheme = () => setTheme(t => (t === 'light' ? 'dark' : 'light'))

  return (
    <ReportThemeContext.Provider value={{ theme, toggleTheme }}>
      {children}
    </ReportThemeContext.Provider>
  )
}
