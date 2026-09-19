import request from './request'
export interface StockSuggestion { tsCode: string; name: string; industry?: string }
export interface ReportEntry { name: string; path: string; updatedAt: number }
export const searchStocks = (q: string) => request<StockSuggestion[]>(`/api/stocks/search?q=${encodeURIComponent(q)}`, { timeout: 10000 })
export const getReports = (code: string) => request<ReportEntry[]>(`/api/reports/${encodeURIComponent(code)}`)
export const getReport = (code: string, name: string) => request<{ name: string; format: 'markdown' | 'html'; content: string }>(`/api/reports/${encodeURIComponent(code)}/content?name=${encodeURIComponent(name)}`)
export interface SyncJob { id: string; mode: string; status: string; startedAt: string; finishedAt: string | null; exitCode: number | null; log: string }
export const getSyncJobs = () => request<SyncJob[]>('/api/sync/jobs', { timeout: 10000 })
export const launchSync = (mode: 'daily' | 'full') => request<SyncJob[]>({ url: '/api/sync/jobs', method: 'POST', data: { mode }, timeout: 10000 })
