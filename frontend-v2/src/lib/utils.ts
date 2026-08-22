import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function sentimentColor(sentiment: string) {
  switch (sentiment) {
    case 'positive': return 'text-emerald-400'
    case 'negative': return 'text-red-400'
    default: return 'text-slate-400'
  }
}

export function sentimentBg(sentiment: string) {
  switch (sentiment) {
    case 'positive': return 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30'
    case 'negative': return 'bg-red-500/20 text-red-400 border-red-500/30'
    default: return 'bg-slate-500/20 text-slate-400 border-slate-500/30'
  }
}

export function emotionColor(emotion: string) {
  const map: Record<string, string> = {
    anger: 'text-red-400',
    fear: 'text-purple-400',
    disgust: 'text-yellow-600',
    sadness: 'text-blue-400',
    joy: 'text-emerald-400',
    surprise: 'text-amber-400',
    neutral: 'text-slate-400',
  }
  return map[emotion] || 'text-slate-400'
}

export function emotionBg(emotion: string) {
  const map: Record<string, string> = {
    anger: 'bg-red-500/20 text-red-400',
    fear: 'bg-purple-500/20 text-purple-400',
    disgust: 'bg-yellow-500/20 text-yellow-600',
    sadness: 'bg-blue-500/20 text-blue-400',
    joy: 'bg-emerald-500/20 text-emerald-400',
    surprise: 'bg-amber-500/20 text-amber-400',
    neutral: 'bg-slate-500/20 text-slate-400',
  }
  return map[emotion] || 'bg-slate-500/20 text-slate-400'
}

export function priorityColor(priority: string) {
  if (priority.includes('P1')) return 'bg-red-600 text-white'
  if (priority.includes('P2')) return 'bg-orange-500 text-white'
  if (priority.includes('P3')) return 'bg-yellow-500 text-black'
  return 'bg-blue-500 text-white'
}

export function timeAgo(ts: string) {
  const diff = Date.now() - new Date(ts).getTime()
  const mins = Math.floor(diff / 60000)
  if (mins < 1) return 'just now'
  if (mins < 60) return `${mins}m ago`
  const hours = Math.floor(mins / 60)
  if (hours < 24) return `${hours}h ago`
  return `${Math.floor(hours / 24)}d ago`
}
