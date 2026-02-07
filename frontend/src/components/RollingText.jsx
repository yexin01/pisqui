import { useState } from 'react'
import '../styles/RollingText.css'

/**
 * RollingText component with character-by-character hover animation
 * Inspired by ghuynguyen.vercel.app rolling text effect
 */
const RollingText = ({ text, className = '' }) => {
  const [hoveredIndex, setHoveredIndex] = useState(null)

  const characters = text.split('')

  return (
    <span className={`rolling-text ${className}`}>
      {characters.map((char, index) => (
        <span
          key={index}
          className="rolling-char"
          onMouseEnter={() => setHoveredIndex(index)}
          onMouseLeave={() => setHoveredIndex(null)}
          style={{
            transitionDelay: `${index * 0.015}s`
          }}
        >
          <span className="char-wrapper">
            <span className={`char-original ${hoveredIndex === index ? 'char-hovered' : ''}`}>
              {char === ' ' ? '\u00A0' : char}
            </span>
            <span className="char-alternate">
              {char === ' ' ? '\u00A0' : char}
            </span>
          </span>
        </span>
      ))}
    </span>
  )
}

export default RollingText
