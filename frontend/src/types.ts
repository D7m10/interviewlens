export type Lang = 'ar' | 'en'
export type Bi = { ar: string; en: string }

export interface Word { w: string; s: number; e: number }

export interface Content {
  answered?: 'yes' | 'partial' | 'no'
  off_topic?: boolean
  has_example?: boolean
  length_label?: 'too_short' | 'ok' | 'too_long'
  organization?: 'organized' | 'somewhat' | 'fragmented'
  question_type?: 'personal' | 'technical' | 'behavioral' | 'other'
  evidence_quote?: string
}

export type Metrics = Record<string, number | null | undefined | unknown>

export interface Question {
  index: number
  question_text: string
  question_title?: string
  q_start: number
  q_end: number
  a_start: number
  a_end: number
  metrics: Metrics
  content: Content
  z: Record<string, number | null>
  flags: Record<string, 'higher' | 'lower'>
  indicators: Record<string, 'up' | 'down' | 'same' | 'na'>
  labels: { speech_rate: string; answer_pattern: string }
}

export interface Evidence {
  metric: string
  value: number | null
  baseline: number | null
  z?: number | null
  direction?: string
  diff?: number | null
}

export interface Observation {
  id: string
  question_index: number
  question_title: string
  timestamp_s: number
  timestamp: string
  severity: 'high' | 'medium' | 'low'
  evidence: Evidence[]
  content_flags: string[]
  text: Bi
}

export interface TipEvidence {
  question_index: number | null
  timestamp_s: number | null
  timestamp: string | null
  metric: string
  value: number | null
  baseline: number | null
}

export interface Tip { id: string; key: string; text: Bi; evidence: TipEvidence[] }

export interface StartEndRow { metric: string; first: number; last: number; changed: boolean; direction: string }

export interface Trends {
  progression: { metric: string; rho: number; direction: string; first: number; last: number }[]
  start_vs_end: { k: number; first_indices: number[]; last_indices: number[]; metrics: StartEndRow[] } | null
  by_type: Record<string, Record<string, number | null>>
  type_comparisons: { metric: string; type_a: string; type_b: string; a: number; b: number }[]
  statements: { kind: string; metric: string | null; text: Bi }[]
}

export interface Report {
  job_id: string
  duration_s: number
  has_video: boolean
  language?: string
  analysis_source: string
  filename?: string
  is_sample?: boolean
  media_url: string | null
  disclaimer: Bi
  warnings: { code: string; text: Bi }[]
  metric_specs: Record<string, { min_diff: number; unit: string; name: Bi }>
  baseline: Record<string, number | null>
  questions: Question[]
  observations: Observation[]
  trends: Trends
  tips: Tip[]
  transcript: { language?: string; words: Word[] }
}

export interface JobStatus {
  job_id: string
  stage: string
  progress: number
  error: string | null
  filename?: string
}
