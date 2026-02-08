import { createContext, useState, useEffect, useContext } from 'react'

/**
 * Global Theme Context - Manages light/dark theme for the entire application
 *
 * Features:
 * - Persists theme preference in localStorage
 * - Applies theme via data-theme attribute on <html>
 * - Syncs with report theme (unified state)
 */

export const GlobalThemeContext = createContext({
  theme: 'dark',
  toggleTheme: () => {},
  setTheme: () => {},
})

export function GlobalThemeProvider({ children }) {
  const [theme, setThemeState] = useState(() => {
    // Check for existing theme preference (unified key)
    const stored = localStorage.getItem('pisqui-theme')
    if (stored) return stored

    // Fallback to report theme if it exists (for migration)
    const reportTheme = localStorage.getItem('pisqui-report-theme')
    if (reportTheme) {
      localStorage.setItem('pisqui-theme', reportTheme)
      return reportTheme
    }

    // Default to dark theme (matches current design)
    return 'dark'
  })

  useEffect(() => {
    // Apply theme to HTML element
    document.documentElement.setAttribute('data-theme', theme)
    document.documentElement.setAttribute('data-report-theme', theme)

    // Persist to localStorage
    localStorage.setItem('pisqui-theme', theme)
    localStorage.setItem('pisqui-report-theme', theme) // Keep in sync
  }, [theme])

  const setTheme = (newTheme) => {
    setThemeState(newTheme)
  }

  const toggleTheme = () => {
    setThemeState(prev => prev === 'light' ? 'dark' : 'light')
  }

  return (
    <GlobalThemeContext.Provider value={{ theme, toggleTheme, setTheme }}>
      {children}
    </GlobalThemeContext.Provider>
  )
}

export function useGlobalTheme() {
  const context = useContext(GlobalThemeContext)
  if (!context) {
    throw new Error('useGlobalTheme must be used within GlobalThemeProvider')
  }
  return context
}
