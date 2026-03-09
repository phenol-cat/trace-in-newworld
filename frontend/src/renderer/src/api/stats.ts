// 统计相关接口封装
import { apiFetch } from './client'
import type { StatsRow } from './types'

// 支持的时间范围
export type StatsRange = 'today' | 'week' | 'month'

// 调用后端 /api/stats/{range}
export async function getStats(range: StatsRange, baseUrl: string): Promise<StatsRow[]> {
  return await apiFetch<StatsRow[]>(`/api/stats/${range}`, { baseUrl })
}



