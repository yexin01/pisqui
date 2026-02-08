import {
  Award, MapPin, BarChart3, Users, Lock,
  Compass, Target, Eye, AlertTriangle, Shield, CheckCircle
} from 'lucide-react'

export const MARKET_ENTRY_SECTIONS = [
  { key: 'executive_summary',              label: 'Executive Summary',             icon: Award,         accent: 'var(--rpt-section-overview)',    tag: 'OVERVIEW' },
  { key: 'market_definition',              label: 'Market Definition',             icon: MapPin,        accent: 'var(--rpt-section-scope)',       tag: 'SCOPE' },
  { key: 'market_size_and_attractiveness', label: 'Market Size & Attractiveness',  icon: BarChart3,     accent: 'var(--rpt-section-sizing)',      tag: 'SIZING' },
  { key: 'competitive_landscape',          label: 'Competitive Landscape',         icon: Users,         accent: 'var(--rpt-section-competition)', tag: 'COMPETITION' },
  { key: 'entry_barriers',                label: 'Entry Barriers',                icon: Lock,          accent: 'var(--rpt-section-barriers)',    tag: 'BARRIERS' },
  { key: 'entry_options',                 label: 'Entry Options',                 icon: Compass,       accent: 'var(--rpt-section-options)',     tag: 'OPTIONS' },
  { key: 'recommendation',                label: 'Recommendation',                icon: Target,        accent: 'var(--rpt-section-decision)',    tag: 'DECISION', highlight: true },
  { key: 'key_assumptions',               label: 'Key Assumptions',               icon: Eye,           accent: 'var(--rpt-section-assumptions)', tag: 'ASSUMPTIONS' },
  { key: 'key_risks',                     label: 'Key Risks',                     icon: AlertTriangle, accent: 'var(--rpt-section-risks)',       tag: 'RISKS' },
  { key: 'kill_criteria',                 label: 'Kill Criteria',                 icon: Shield,        accent: 'var(--rpt-section-kill)',        tag: 'STOP CONDITIONS' },
  { key: 'confidence_assessment',          label: 'Confidence Assessment',         icon: CheckCircle,   accent: 'var(--rpt-section-confidence)',  tag: 'CONFIDENCE' },
]

export function getSections(analysisType) {
  switch (analysisType) {
    case 'market_entry':
      return MARKET_ENTRY_SECTIONS
    default:
      return MARKET_ENTRY_SECTIONS
  }
}
