// 专注（番茄钟）相关接口封装
import { apiFetch } from './client'
import type { FocusEndRequest, FocusEndResponse, FocusStartRequest, FocusStartResponse } from './types'

// 开始专注：对应后端 /api/focus/start
export async function startFocus(req: FocusStartRequest, baseUrl: string): Promise<FocusStartResponse> {
  return await apiFetch<FocusStartResponse>('/api/focus/start', {
    method: 'POST',
    baseUrl,
    body: JSON.stringify(req)
  })
}

// 结束专注：对应后端 /api/focus/end
export async function endFocus(req: FocusEndRequest, baseUrl: string): Promise<FocusEndResponse> {
  return await apiFetch<FocusEndResponse>('/api/focus/end', {
    method: 'POST',
    baseUrl,
    body: JSON.stringify(req)
  })
}



