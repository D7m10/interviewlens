export type Lang = 'ar' | 'en'
export type Bi = { ar: string; en: string }

export interface Word { w: string; s: number; e: number }

export type QType = 'personal' | 'technical' | 'behavioral' | 'other'
export type PointStatus = 'covered' | 'partial' | 'not_covered'
export type MatchStatus = 'answered' | 'partial' | 'not_answered' | 'not_detected' | 'no_answer'

/** How a question was located: certainty 0-1 from score + margin over the best alternative. */
export interface MatchInfo {
  status: 'confirmed' | 'needs_review' | 'not_detected' | 'manual' | 'additional'
  confidence?: number | null
  score?: number | null
  margin?: number | null
  source?: string
  out_of_order?: boolean
  speaker_verified?: boolean
  disputed?: boolean
}
export type Decision = 'advance' | 'hold' | 'reject' | 'undecided'

export interface PointCoverage { point: string; status: PointStatus; quote: string; time_s: number | null }

export interface Content {
  answered?: 'yes' | 'partial' | 'no' | null
  no_answer_detected?: boolean
  off_topic?: boolean
  has_example?: boolean
  length_label?: 'too_short' | 'ok' | 'too_long'
  organization?: 'organized' | 'somewhat' | 'fragmented'
  question_type?: QType
  evidence_quote?: string
  summary?: string
  summary_source?: string
  points?: PointCoverage[]
}

export type Metrics = Record<string, number | null | undefined | unknown>

export interface Question {
  index: number
  question_id: string | null
  source: 'entered' | 'additional' | 'detected'
  question_text: string
  question_title?: string
  spoken_text?: string
  q_start: number
  q_end: number
  a_start: number
  a_end: number
  metrics: Metrics
  content: Content
  match_status: MatchStatus
  match?: MatchInfo
  needs_review?: boolean
  answer_detected?: boolean
  points_covered: number
  points_partial: number
  points_total: number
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
  question_id: string | null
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

export interface Tip { id: string; key: string; question_index: number | null; text: Bi; evidence: TipEvidence[] }

export interface StartEndRow { metric: string; first: number; last: number; changed: boolean; direction: string }

export interface Trends {
  progression: { metric: string; rho: number; direction: string; first: number; last: number }[]
  start_vs_end: { k: number; first_indices: number[]; last_indices: number[]; metrics: StartEndRow[] } | null
  by_type: Record<string, Record<string, number | null>>
  type_comparisons: { metric: string; type_a: string; type_b: string; a: number; b: number }[]
  statements: { kind: string; metric: string | null; text: Bi }[]
}

export interface QuestionDef { id?: string; order?: number; text: string; type: QType; expected_points: string[] }

export interface EnteredQuestion extends QuestionDef {
  id: string
  order: number
  status: 'detected' | 'not_detected'
  segment_index: number | null
  match_status: MatchStatus
  match?: MatchInfo
}

export interface InterviewInfo {
  id: string
  job_title: string
  language: 'ar' | 'en' | 'auto'
  candidate_label: string
  criteria: string
  created_at: number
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
  interview: InterviewInfo | null
  entered_questions: EnteredQuestion[]
  not_detected: string[]
  needs_review_count?: number
  speaker_roles_verified?: boolean
  match_log?: Record<string, unknown>[]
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

export interface Notes { general: string; per_question: Record<string, string>; decision: Decision | null; updated_at?: number | null }

export interface Interview extends InterviewInfo {
  questions: (QuestionDef & { id: string; order: number })[]
  consent: boolean
  status?: JobStatus
  notes?: Notes
}

export interface PositionInterview {
  id: string; candidate_label: string; created_at: number; stage: string | null; error: string | null
  decision: Decision | null; question_count: number
}
export interface Position { job_title: string; interviews: PositionInterview[] }

export interface Template { id: string; name: string; job_title: string; questions: QuestionDef[] }

/** Key used for per-question notes: entered question id, or the segment index for additional questions. */
export const noteKey = (q: { question_id: string | null; index: number }) => q.question_id ?? `seg-${q.index}`
