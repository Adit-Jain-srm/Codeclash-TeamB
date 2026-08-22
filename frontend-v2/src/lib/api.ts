const API_URL = import.meta.env.VITE_API_URL || ''

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) throw new Error(`API error: ${res.status}`)
  return res.json()
}

export const api = {
  getDashboard: () => request<any>('/api/dashboard'),
  getTrends: (bucket = 30) => request<any>(`/api/trends?bucket_minutes=${bucket}`),
  getPosts: (limit = 50, sentiment?: string) => {
    let url = `/api/posts?limit=${limit}`
    if (sentiment) url += `&sentiment=${sentiment}`
    return request<any>(url)
  },
  getKeywords: () => request<any>('/api/keywords'),
  addKeyword: (term: string) => request<any>('/api/keywords', { method: 'POST', body: JSON.stringify({ term }) }),
  deleteKeyword: (term: string) => request<any>(`/api/keywords/${term}`, { method: 'DELETE' }),
  getIncidents: () => request<any>('/api/incidents'),
  addComment: (id: string | number, author: string, body: string, kind = 'comment') =>
    request<any>(`/api/incidents/${id}/comments`, { method: 'POST', body: JSON.stringify({ author, body, kind }) }),
  updateStatus: (id: string | number, status: string) =>
    request<any>(`/api/incidents/${id}/status`, { method: 'POST', body: JSON.stringify({ status }) }),
  simulateMock: (brand = 'nimbuspay', hours = 6) =>
    request<any>('/api/ingest/mock', { method: 'POST', body: JSON.stringify({ brand, hours }) }),
  analyzeText: (text: string) => request<any>('/api/analyze', { method: 'POST', body: JSON.stringify({ text }) }),
  runDetection: () => request<any>('/api/detect', { method: 'POST' }),
  getEmotions: () => request<any>('/api/dashboard/emotions'),
  reset: () => request<any>('/api/reset', { method: 'POST' }),
  health: () => request<any>('/api/health'),
}
