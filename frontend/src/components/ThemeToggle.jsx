import { Sun, Moon } from 'lucide-react'
import { useGlobalTheme } from '../contexts/GlobalThemeContext'
import '../styles/ThemeToggle.css'

/**
 * ThemeToggle - Global theme switcher component
 *
 * Features:
 * - Switches between light and dark themes
 * - Accessible button with icons
 * - Smooth transition animations
 */
export default function ThemeToggle() {
  const { theme, toggleTheme } = useGlobalTheme()

  return (
    <button
      className="theme-toggle"
      onClick={toggleTheme}
      aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
      title={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
    >
      <div className={`theme-toggle-inner ${theme === 'light' ? 'light' : 'dark'}`}>
        <Sun className="theme-icon theme-icon-light" size={18} />
        <Moon className="theme-icon theme-icon-dark" size={18} />
      </div>
    </button>
  )
}
