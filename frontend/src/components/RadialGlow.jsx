import { useEffect, useRef, useState } from 'react'
import '../styles/RadialGlow.css'

/**
 * RadialGlow component that creates a cursor-following spotlight effect
 * Inspired by ghuynguyen.vercel.app radial gradient lighting
 */
const RadialGlow = ({ children, className = '', intensity = 0.4 }) => {
  const containerRef = useRef(null)
  const [glowPosition, setGlowPosition] = useState({ x: 50, y: 50 })
  const [isActive, setIsActive] = useState(false)

  useEffect(() => {
    const container = containerRef.current
    if (!container) return

    const handleMouseMove = (e) => {
      const rect = container.getBoundingClientRect()
      const x = ((e.clientX - rect.left) / rect.width) * 100
      const y = ((e.clientY - rect.top) / rect.height) * 100

      setGlowPosition({ x, y })
      setIsActive(true)
    }

    const handleMouseLeave = () => {
      setIsActive(false)
    }

    container.addEventListener('mousemove', handleMouseMove)
    container.addEventListener('mouseleave', handleMouseLeave)

    return () => {
      container.removeEventListener('mousemove', handleMouseMove)
      container.removeEventListener('mouseleave', handleMouseLeave)
    }
  }, [])

  return (
    <div
      ref={containerRef}
      className={`radial-glow ${className}`}
      style={{
        '--glow-x': `${glowPosition.x}%`,
        '--glow-y': `${glowPosition.y}%`,
        '--glow-opacity': isActive ? intensity : 0
      }}
    >
      {children}
    </div>
  )
}

export default RadialGlow
