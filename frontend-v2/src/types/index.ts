export interface Post {
  id: number | string
  external_id?: string
  text: string
  source: string
  timestamp: string
  matched_keyword?: string
  sentiment: 'positive' | 'neutral' | 'negative'
  confidence: number
  compound: number
  emotion: string
  emotion_confidence: number
  explanation: { token: string; weight: number }[]
}

export interface Incident {
  id: number | string
  created_at: string
  time_bucket: string
  severity_score: number
  priority: string
  neg_volume: number
  total_volume: number
  factors: { volume: number; velocity: number; keyword_importance: number }
  topics: { term: string; score: number }[]
  sample_posts: string[]
  ai_summary: string | null
  dominant_emotion: string | null
  status: string
  comments: Comment[]
}

export interface Comment {
  id: number | string
  incident_id: number | string
  author: string
  body: string
  kind: string
  created_at: string
}

export interface DashboardData {
  total_mentions: number
  sentiment_breakdown: { positive: number; neutral: number; negative: number }
  negative_ratio: number
  trending_negative_topics: { term: string; score: number }[]
  emotion_breakdown: Record<string, number>
  open_incidents: number
  recent_posts: Post[]
}

export interface TrendBucket {
  time: string
  positive: number
  neutral: number
  negative: number
  total: number
  neg_ratio: number
}

export interface Spike {
  time: string
  negative: number
  baseline_avg: number
  z_score: number
  rate_of_change: number
  neg_ratio: number
}
