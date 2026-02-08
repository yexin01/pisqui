import { 
  Globe, 
  Compass,
  Megaphone,
  Tag,
  Banknote,
  Users,
  Calculator
} from 'lucide-react'

/**
 * Icon mapping for the 6 analysis types.
 * Uses Lucide icons for a clean, professional look.
 * 
 * Analysis Types:
 * 1. Strategic Assessment - compass
 * 2. Go-To-Market / Channel Audit - megaphone
 * 3. Pricing & Packaging Review - tag
 * 4. 30-90 Day Cash / Runway Plan - banknote
 * 5. Acquisition & Retention Diagnostic - users
 * 6. Market Entry Quick Scan - globe
 */
const iconMap = {
  'compass': Compass,
  'megaphone': Megaphone,
  'tag': Tag,
  'banknote': Banknote,
  'users': Users,
  'globe': Globe,
  'calculator': Calculator
}

/**
 * Analysis type icon component.
 */
function AnalysisIcon({ icon, size = 24 }) {
  const IconComponent = iconMap[icon] || Compass
  return <IconComponent size={size} />
}

export default AnalysisIcon
