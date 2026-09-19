import request from './request'

export interface ValuationResult {
  analysis: string
  model_used: string
  generated_at: string
}

export interface ValuationSaveResult {
  path: string
}

export interface AIConnectionConfig {
  apiUrl?: string
  apiKey?: string
  model?: string
}

export function generateValuation(tsCode: string, config: AIConnectionConfig = {}) {
  return request<ValuationResult>({
    url: '/api/ai/valuation',
    timeout: 600000,
    method: 'POST',
    data: {
      ts_code: tsCode,
      api_url: config.apiUrl || undefined,
      api_key: config.apiKey || undefined,
      model: config.model || undefined,
    },
  })
}

export function saveValuation(tsCode: string, content: string) {
  return request<ValuationSaveResult>({
    url: '/api/ai/valuation/save',
    method: 'POST',
    data: { ts_code: tsCode, content },
  })
}
