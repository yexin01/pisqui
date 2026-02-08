import {
  Award, MapPin, BarChart3, Users, Lock,
  Compass, Target, Eye, AlertTriangle, Shield, CheckCircle,
  Activity, Globe, Layers, GitBranch,
  Calculator, TrendingUp, Gauge, SlidersHorizontal, Zap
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

export const STRATEGIC_ASSESSMENT_SECTIONS = [
  { key: 'executive_summary',     label: 'Executive Summary',      icon: Award,          accent: 'var(--rpt-section-overview)',    tag: 'OVERVIEW' },
  { key: 'current_state_diagnosis', label: 'Current State Diagnosis', icon: Activity,      accent: 'var(--rpt-section-scope)',       tag: 'DIAGNOSIS' },
  { key: 'external_context',      label: 'External Context',       icon: Globe,          accent: 'var(--rpt-section-sizing)',      tag: 'CONTEXT' },
  { key: 'strategic_options',     label: 'Strategic Options',      icon: Layers,         accent: 'var(--rpt-section-options)',     tag: 'OPTIONS' },
  { key: 'option_evaluation',     label: 'Option Evaluation',      icon: GitBranch,      accent: 'var(--rpt-section-competition)', tag: 'EVALUATION' },
  { key: 'recommendation',        label: 'Recommendation',         icon: Target,         accent: 'var(--rpt-section-decision)',    tag: 'DECISION', highlight: true },
  { key: 'key_assumptions',       label: 'Key Assumptions',        icon: Eye,            accent: 'var(--rpt-section-assumptions)', tag: 'ASSUMPTIONS' },
  { key: 'key_risks',             label: 'Key Risks',              icon: AlertTriangle,  accent: 'var(--rpt-section-risks)',       tag: 'RISKS' },
  { key: 'kill_criteria',         label: 'Kill Criteria',          icon: Shield,         accent: 'var(--rpt-section-kill)',        tag: 'STOP CONDITIONS' },
  { key: 'confidence_assessment', label: 'Confidence Assessment',  icon: CheckCircle,    accent: 'var(--rpt-section-confidence)',  tag: 'CONFIDENCE' },
]

export const UNIT_ECONOMICS_SECTIONS = [
  { key: 'executive_summary',           label: 'Executive Summary',           icon: Award,              accent: 'var(--rpt-section-overview)',    tag: 'OVERVIEW' },
  { key: 'metric_definitions',          label: 'Metric Definitions',          icon: Calculator,         accent: 'var(--rpt-section-scope)',       tag: 'DEFINITIONS' },
  { key: 'baseline_unit_economics',     label: 'Baseline Unit Economics',     icon: BarChart3,          accent: 'var(--rpt-section-sizing)',      tag: 'BASELINE' },
  { key: 'sustainability_assessment',   label: 'Sustainability Assessment',   icon: Gauge,              accent: 'var(--rpt-section-competition)', tag: 'SUSTAINABILITY' },
  { key: 'sensitivity_scenarios',       label: 'Sensitivity Scenarios',       icon: SlidersHorizontal,  accent: 'var(--rpt-section-barriers)',    tag: 'SCENARIOS' },
  { key: 'key_levers',                  label: 'Key Levers',                  icon: Zap,                accent: 'var(--rpt-section-options)',     tag: 'LEVERS' },
  { key: 'recommendation',              label: 'Recommendation',              icon: Target,             accent: 'var(--rpt-section-decision)',    tag: 'VERDICT', highlight: true },
  { key: 'key_assumptions',             label: 'Key Assumptions',             icon: Eye,                accent: 'var(--rpt-section-assumptions)', tag: 'ASSUMPTIONS' },
  { key: 'key_risks',                   label: 'Key Risks',                   icon: AlertTriangle,      accent: 'var(--rpt-section-risks)',       tag: 'RISKS' },
  { key: 'kill_criteria',               label: 'Kill Criteria',               icon: Shield,             accent: 'var(--rpt-section-kill)',        tag: 'STOP CONDITIONS' },
  { key: 'confidence_assessment',        label: 'Confidence Assessment',       icon: CheckCircle,        accent: 'var(--rpt-section-confidence)',  tag: 'CONFIDENCE' },
]

export function getSections(analysisType) {
  switch (analysisType) {
    case 'market_entry':
      return MARKET_ENTRY_SECTIONS
    case 'strategic_assessment':
      return STRATEGIC_ASSESSMENT_SECTIONS
    case 'unit_economics':
      return UNIT_ECONOMICS_SECTIONS
    default:
      return MARKET_ENTRY_SECTIONS
  }
}
