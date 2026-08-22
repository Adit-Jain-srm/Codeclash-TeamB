import { useState, useEffect, useCallback } from 'react'
import { api } from './lib/api'
import { cn, sentimentBg, emotionBg, priorityColor, timeAgo } from './lib/utils'
import {
  AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend
} from 'recharts'
import { Activity, AlertTriangle, TrendingDown, MessageSquare, Zap, RefreshCw, Search, Plus, X } from 'lucide-react'
import type { DashboardData, Post, Incident, TrendBucket, Spike } from './types'

const SENTIMENT_COLORS = { positive: '#10b981', neutral: '#64748b', negative: '#ef4444' }
const EMOTION_COLORS: Record<string, string> = {
  anger: '#ef4444', fear: '#a855f7', disgust: '#a16207',
  sadness: '#3b82f6', joy: '#10b981', surprise: '#f59e0b', neutral: '#64748b'
}

type Tab = 'dashboard' | 'incidents' | 'feed'

export default function App() {
  const [tab, setTab] = useState<Tab>('dashboard')
  const [dashboard, setDashboard] = useState<DashboardData | null>(null)
  const [trends, setTrends] = useState<{ series: TrendBucket[]; spikes: Spike[] }>({ series: [], spikes: [] })
  const [posts, setPosts] = useState<Post[]>([])
  const [incidents, setIncidents] = useState<Incident[]>([])
  const [keywords, setKeywords] = useState<string[]>([])
  const [loading, setLoading] = useState(false)
  const [newKeyword, setNewKeyword] = useState('')
  const [analyzeText, setAnalyzeText] = useState('')
  const [analyzeResult, setAnalyzeResult] = useState<any>(null)

  const refresh = useCallback(async () => {
    try {
      const [d, t, p, k, i] = await Promise.all([
        api.getDashboard(),
        api.getTrends(60),
        api.getPosts(100),
        api.getKeywords(),
        api.getIncidents(),
      ])
      setDashboard(d)
      setTrends(t)
      setPosts(p.posts)
      setKeywords(k.keywords)
      setIncidents(i.incidents)
    } catch (e) { console.error('Refresh failed:', e) }
  }, [])

  useEffect(() => { refresh() }, [refresh])
  useEffect(() => {
    const interval = setInterval(refresh, 10000)
    return () => clearInterval(interval)
  }, [refresh])

  const handleSimulate = async () => {
    setLoading(true)
    try {
      await api.simulateMock()
      await refresh()
    } finally { setLoading(false) }
  }

  const handleAddKeyword = async () => {
    if (!newKeyword.trim()) return
    await api.addKeyword(newKeyword.trim())
    setNewKeyword('')
    await refresh()
  }

  const handleAnalyze = async () => {
    if (!analyzeText.trim()) return
    const result = await api.analyzeText(analyzeText)
    setAnalyzeResult(result)
  }

  return (
    <div className="min-h-screen bg-slate-950">
      {/* Header */}
      <header className="border-b border-slate-800 bg-slate-900/80 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-[1600px] mx-auto px-6 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-red-500 to-orange-500 flex items-center justify-center">
              <Activity className="w-4 h-4 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-white">PulseGuard</h1>
              <p className="text-xs text-slate-400">AI Sentiment Monitor</p>
            </div>
          </div>

          <nav className="flex gap-1 bg-slate-800 rounded-lg p-1">
            {(['dashboard', 'incidents', 'feed'] as Tab[]).map(t => (
              <button key={t} onClick={() => setTab(t)}
                className={cn('px-4 py-1.5 rounded-md text-sm font-medium transition-colors',
                  tab === t ? 'bg-slate-700 text-white' : 'text-slate-400 hover:text-white')}>
                {t.charAt(0).toUpperCase() + t.slice(1)}
              </button>
            ))}
          </nav>

          <div className="flex items-center gap-2">
            <div className="flex items-center gap-1 bg-slate-800 rounded-lg px-3 py-1.5">
              <input value={newKeyword} onChange={e => setNewKeyword(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && handleAddKeyword()}
                placeholder="Track keyword..." className="bg-transparent text-sm text-white placeholder-slate-500 outline-none w-32" />
              <button onClick={handleAddKeyword} className="text-slate-400 hover:text-white"><Plus className="w-4 h-4" /></button>
            </div>
            <button onClick={handleSimulate} disabled={loading}
              className="flex items-center gap-2 px-4 py-1.5 bg-gradient-to-r from-orange-500 to-red-500 text-white text-sm font-medium rounded-lg hover:opacity-90 disabled:opacity-50 transition-opacity">
              <Zap className="w-4 h-4" />{loading ? 'Simulating...' : 'Simulate Crisis'}
            </button>
            <button onClick={refresh} className="p-2 text-slate-400 hover:text-white"><RefreshCw className="w-4 h-4" /></button>
          </div>
        </div>
        {keywords.length > 0 && (
          <div className="max-w-[1600px] mx-auto px-6 pb-2 flex gap-2 flex-wrap">
            {keywords.map(k => (
              <span key={k} className="flex items-center gap-1 px-2 py-0.5 bg-slate-800 rounded text-xs text-slate-300">
                #{k}
                <button onClick={async () => { await api.deleteKeyword(k); refresh() }} className="text-slate-500 hover:text-red-400"><X className="w-3 h-3" /></button>
              </span>
            ))}
          </div>
        )}
      </header>

      <main className="max-w-[1600px] mx-auto px-6 py-6">
        {tab === 'dashboard' && dashboard && <DashboardTab dashboard={dashboard} trends={trends} />}
        {tab === 'incidents' && <IncidentsTab incidents={incidents} onRefresh={refresh} />}
        {tab === 'feed' && <FeedTab posts={posts} analyzeText={analyzeText} setAnalyzeText={setAnalyzeText} analyzeResult={analyzeResult} onAnalyze={handleAnalyze} />}
        {!dashboard && tab === 'dashboard' && (
          <div className="text-center py-20 text-slate-500">
            <Activity className="w-12 h-12 mx-auto mb-4 opacity-50" />
            <p className="text-lg">No data yet. Click "Simulate Crisis" to generate mock data.</p>
          </div>
        )}
      </main>
    </div>
  )
}

function DashboardTab({ dashboard, trends }: { dashboard: DashboardData; trends: { series: TrendBucket[]; spikes: Spike[] } }) {
  const { sentiment_breakdown: sb, emotion_breakdown: eb } = dashboard
  const pieData = [
    { name: 'Positive', value: sb.positive, color: SENTIMENT_COLORS.positive },
    { name: 'Neutral', value: sb.neutral, color: SENTIMENT_COLORS.neutral },
    { name: 'Negative', value: sb.negative, color: SENTIMENT_COLORS.negative },
  ]

  return (
    <div className="space-y-6">
      {/* KPI Cards */}
      <div className="grid grid-cols-5 gap-4">
        <KPICard label="Total Mentions" value={dashboard.total_mentions} icon={<Activity className="w-5 h-5" />} />
        <KPICard label="Positive" value={sb.positive} color="text-emerald-400" icon={<TrendingDown className="w-5 h-5 rotate-180" />} />
        <KPICard label="Neutral" value={sb.neutral} color="text-slate-400" />
        <KPICard label="Negative" value={sb.negative} color="text-red-400" icon={<TrendingDown className="w-5 h-5" />} />
        <KPICard label="Open Incidents" value={dashboard.open_incidents} color="text-orange-400" icon={<AlertTriangle className="w-5 h-5" />} />
      </div>

      {/* Trend Chart */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
        <h2 className="text-sm font-semibold text-white mb-4">Sentiment Trend Over Time</h2>
        <ResponsiveContainer width="100%" height={250}>
          <AreaChart data={trends.series}>
            <XAxis dataKey="time" tick={{ fill: '#64748b', fontSize: 11 }} tickFormatter={t => t.slice(11, 16)} />
            <YAxis tick={{ fill: '#64748b', fontSize: 11 }} />
            <Tooltip contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8 }} />
            <Area type="monotone" dataKey="positive" stackId="1" fill="#10b981" stroke="#10b981" fillOpacity={0.6} />
            <Area type="monotone" dataKey="neutral" stackId="1" fill="#64748b" stroke="#64748b" fillOpacity={0.4} />
            <Area type="monotone" dataKey="negative" stackId="1" fill="#ef4444" stroke="#ef4444" fillOpacity={0.7} />
          </AreaChart>
        </ResponsiveContainer>
        {trends.spikes.length > 0 && (
          <div className="mt-3 flex gap-2 flex-wrap">
            {trends.spikes.map((s, i) => (
              <span key={i} className="text-xs px-2 py-1 bg-red-500/20 text-red-400 rounded-full">
                Spike at {s.time.slice(11, 16)} ({s.negative} negative, z={s.z_score})
              </span>
            ))}
          </div>
        )}
      </div>

      <div className="grid grid-cols-3 gap-4">
        {/* Sentiment Donut */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
          <h2 className="text-sm font-semibold text-white mb-4">Sentiment Mix</h2>
          <ResponsiveContainer width="100%" height={200}>
            <PieChart>
              <Pie data={pieData} innerRadius={50} outerRadius={80} dataKey="value" nameKey="name">
                {pieData.map((d, i) => <Cell key={i} fill={d.color} />)}
              </Pie>
              <Legend formatter={(v) => <span className="text-xs text-slate-300">{v}</span>} />
              <Tooltip contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8 }} />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Emotion Distribution */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
          <h2 className="text-sm font-semibold text-white mb-4">Emotion Breakdown</h2>
          <div className="space-y-2">
            {Object.entries(eb || {}).sort((a, b) => b[1] - a[1]).map(([emotion, count]) => {
              const total = Object.values(eb).reduce((s, v) => s + v, 0)
              const pct = total > 0 ? (count / total) * 100 : 0
              return (
                <div key={emotion} className="flex items-center gap-2">
                  <span className="text-xs w-16 text-slate-400 capitalize">{emotion}</span>
                  <div className="flex-1 h-5 bg-slate-800 rounded-full overflow-hidden">
                    <div className="h-full rounded-full transition-all duration-500" style={{ width: `${pct}%`, background: EMOTION_COLORS[emotion] || '#64748b' }} />
                  </div>
                  <span className="text-xs text-slate-400 w-8 text-right">{count}</span>
                </div>
              )
            })}
          </div>
        </div>

        {/* Trending Topics */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
          <h2 className="text-sm font-semibold text-white mb-4">Why Sentiment Is Changing</h2>
          <div className="flex flex-wrap gap-2">
            {dashboard.trending_negative_topics.map((t, i) => (
              <span key={i} className="px-3 py-1.5 bg-red-500/10 border border-red-500/20 text-red-300 text-xs rounded-full font-medium">
                {t.term} <span className="text-red-500/60">({t.score.toFixed(1)})</span>
              </span>
            ))}
            {dashboard.trending_negative_topics.length === 0 && <p className="text-sm text-slate-500">No negative topics detected</p>}
          </div>
        </div>
      </div>
    </div>
  )
}

function KPICard({ label, value, color, icon }: { label: string; value: number; color?: string; icon?: React.ReactNode }) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs text-slate-400">{label}</span>
        {icon && <span className={color || 'text-slate-400'}>{icon}</span>}
      </div>
      <span className={cn('text-2xl font-bold', color || 'text-white')}>{value}</span>
    </div>
  )
}

function IncidentsTab({ incidents, onRefresh }: { incidents: Incident[]; onRefresh: () => void }) {
  const [commentAuthor] = useState('Analyst')
  const [commentText, setCommentText] = useState('')
  const [activeIncident, setActiveIncident] = useState<string | number | null>(null)

  const handleComment = async (id: string | number) => {
    if (!commentText.trim()) return
    await api.addComment(id, commentAuthor, commentText)
    setCommentText('')
    onRefresh()
  }

  if (incidents.length === 0) {
    return (
      <div className="text-center py-20 text-slate-500">
        <AlertTriangle className="w-12 h-12 mx-auto mb-4 opacity-50" />
        <p>No incidents detected yet. Simulate a crisis to see spike detection in action.</p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {incidents.map(inc => (
        <div key={inc.id} className="bg-slate-900 border border-slate-800 rounded-xl p-6">
          <div className="flex items-start justify-between mb-3">
            <div className="flex items-center gap-3">
              <span className={cn('px-2 py-1 rounded text-xs font-bold', priorityColor(inc.priority))}>{inc.priority}</span>
              <span className="text-sm text-slate-400">{timeAgo(inc.time_bucket)}</span>
              <span className="text-xs text-slate-500">Score: {inc.severity_score}</span>
            </div>
            <span className={cn('px-2 py-0.5 rounded text-xs', inc.status === 'open' ? 'bg-red-500/20 text-red-400' : 'bg-green-500/20 text-green-400')}>{inc.status}</span>
          </div>

          {inc.ai_summary && (
            <div className="mb-4 p-3 bg-gradient-to-r from-purple-500/10 to-blue-500/10 border border-purple-500/20 rounded-lg">
              <p className="text-xs text-purple-300 font-medium mb-1">AI Summary</p>
              <p className="text-sm text-slate-200">{inc.ai_summary}</p>
            </div>
          )}

          {inc.dominant_emotion && (
            <span className={cn('inline-block px-2 py-0.5 rounded text-xs mb-3', emotionBg(inc.dominant_emotion))}>
              Dominant: {inc.dominant_emotion}
            </span>
          )}

          <div className="flex gap-2 flex-wrap mb-3">
            {inc.topics.map((t, i) => (
              <span key={i} className="text-xs px-2 py-0.5 bg-slate-800 text-slate-300 rounded">{t.term}</span>
            ))}
          </div>

          {inc.sample_posts.length > 0 && (
            <div className="mb-4 space-y-1">
              <p className="text-xs text-slate-500 mb-1">Sample posts:</p>
              {inc.sample_posts.slice(0, 2).map((p, i) => (
                <p key={i} className="text-xs text-slate-400 italic truncate">"{p}"</p>
              ))}
            </div>
          )}

          {/* Comments */}
          {inc.comments.length > 0 && (
            <div className="mb-3 space-y-2 border-t border-slate-800 pt-3">
              {inc.comments.map(c => (
                <div key={c.id} className="flex gap-2">
                  <span className="text-xs font-medium text-slate-300">{c.author}:</span>
                  <span className="text-xs text-slate-400">{c.body}</span>
                  <span className="text-xs text-slate-600 ml-auto">{timeAgo(c.created_at)}</span>
                </div>
              ))}
            </div>
          )}

          <div className="flex gap-2 border-t border-slate-800 pt-3">
            <input value={activeIncident === inc.id ? commentText : ''} onChange={e => { setActiveIncident(inc.id); setCommentText(e.target.value) }}
              onFocus={() => setActiveIncident(inc.id)} placeholder="Add comment or action note..."
              className="flex-1 px-3 py-1.5 bg-slate-800 text-sm text-white rounded-lg outline-none placeholder-slate-500" />
            <button onClick={() => handleComment(inc.id)}
              className="px-3 py-1.5 bg-slate-700 text-xs text-white rounded-lg hover:bg-slate-600">
              <MessageSquare className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      ))}
    </div>
  )
}

function FeedTab({ posts, analyzeText, setAnalyzeText, analyzeResult, onAnalyze }: any) {
  return (
    <div className="grid grid-cols-3 gap-6">
      <div className="col-span-2 space-y-2">
        <h2 className="text-sm font-semibold text-white mb-3">Recent Mentions</h2>
        {posts.map((p: Post) => (
          <div key={p.id} className={cn('bg-slate-900 border-l-2 border-slate-800 rounded-lg p-3 flex items-start gap-3',
            p.sentiment === 'negative' ? 'border-l-red-500' : p.sentiment === 'positive' ? 'border-l-emerald-500' : 'border-l-slate-600')}>
            <div className="flex-1 min-w-0">
              <p className="text-sm text-slate-200 mb-1">{p.text}</p>
              <div className="flex items-center gap-2 flex-wrap">
                <span className="text-xs text-slate-500">{p.source}</span>
                <span className={cn('text-xs px-1.5 py-0.5 rounded border', sentimentBg(p.sentiment))}>{p.sentiment}</span>
                {p.emotion && p.emotion !== 'neutral' && (
                  <span className={cn('text-xs px-1.5 py-0.5 rounded', emotionBg(p.emotion))}>{p.emotion}</span>
                )}
                <span className="text-xs text-slate-600">{timeAgo(p.timestamp)}</span>
                <span className="text-xs text-slate-600">conf: {(p.confidence * 100).toFixed(0)}%</span>
              </div>
            </div>
          </div>
        ))}
        {posts.length === 0 && <p className="text-slate-500 text-sm">No posts yet.</p>}
      </div>

      {/* Live Analyzer */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 h-fit sticky top-24">
        <h2 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Search className="w-4 h-4" /> Live AI Analyzer</h2>
        <textarea value={analyzeText} onChange={e => setAnalyzeText(e.target.value)} rows={4}
          placeholder="Paste any text to analyze sentiment + emotion..."
          className="w-full bg-slate-800 text-sm text-white rounded-lg p-3 outline-none placeholder-slate-500 resize-none mb-3" />
        <button onClick={onAnalyze} className="w-full py-2 bg-gradient-to-r from-blue-500 to-purple-500 text-white text-sm font-medium rounded-lg hover:opacity-90">
          Analyze
        </button>
        {analyzeResult && (
          <div className="mt-4 space-y-2">
            <div className="flex gap-2">
              <span className={cn('px-2 py-1 rounded text-xs font-bold border', sentimentBg(analyzeResult.label))}>{analyzeResult.label}</span>
              {analyzeResult.emotion && <span className={cn('px-2 py-1 rounded text-xs', emotionBg(analyzeResult.emotion))}>{analyzeResult.emotion}</span>}
            </div>
            <p className="text-xs text-slate-400">Confidence: {(analyzeResult.confidence * 100).toFixed(1)}%</p>
            <p className="text-xs text-slate-400">Model: {analyzeResult.model || 'vader'}</p>
            {analyzeResult.explanation?.length > 0 && (
              <div className="mt-2">
                <p className="text-xs text-slate-500 mb-1">Key tokens:</p>
                <div className="flex flex-wrap gap-1">
                  {analyzeResult.explanation.map((e: any, i: number) => (
                    <span key={i} className={cn('text-xs px-1.5 py-0.5 rounded', e.weight < 0 ? 'bg-red-500/20 text-red-300' : 'bg-emerald-500/20 text-emerald-300')}>
                      {e.token} ({e.weight > 0 ? '+' : ''}{e.weight})
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
