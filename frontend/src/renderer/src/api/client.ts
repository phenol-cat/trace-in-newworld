import { useLocalStorage } from '@vueuse/core'

// 统一的 API 错误结构，方便前端展示
export type ApiError = {
  status?: number
  message: string
  detail?: unknown
}

// 默认后端地址（可以在设置页被用户修改）
const DEFAULT_BASE_URL = 'http://127.0.0.1:8000'

// 使用 localStorage 记住后端地址
export function useApiBaseUrl() {
  return useLocalStorage<string>('tt_api_base_url', DEFAULT_BASE_URL)
}

// 安全读取 JSON，如果不是 JSON 就读成 text
async function safeReadJson(res: Response): Promise<unknown> {
  const ct = res.headers.get('content-type') || ''
  if (ct.includes('application/json')) return await res.json()
  const text = await res.text()
  return text ? { text } : null
}

// 包一层 fetch：自动带上 baseUrl、超时、错误信息封装
export async function apiFetch<T>(
  path: string,
  init?: RequestInit & { timeoutMs?: number; baseUrl?: string }
): Promise<T> {
  const timeoutMs = init?.timeoutMs ?? 12_000
  const baseUrl = init?.baseUrl ?? DEFAULT_BASE_URL
  const url = `${baseUrl}${path.startsWith('/') ? path : `/${path}`}`

  const controller = new AbortController()
  const id = setTimeout(() => controller.abort(), timeoutMs)

  try {
    const res = await fetch(url, {
      ...init,
      signal: controller.signal,
      headers: {
        'content-type': 'application/json',
        ...(init?.headers || {})
      }
    })

    if (!res.ok) {
      const body = await safeReadJson(res)
      const err: ApiError = {
        status: res.status,
        message: `请求失败 (${res.status})`,
        detail: body
      }
      throw err
    }

    return (await safeReadJson(res)) as T
  } catch (e: any) {
    // 统一处理超时
    if (e?.name === 'AbortError') {
      const err: ApiError = { message: `请求超时（>${Math.round(timeoutMs / 1000)}s）` }
      throw err
    }
    // 统一处理网络错误
    if (typeof e?.message === 'string' && e?.status === undefined) {
      const err: ApiError = { message: `网络错误：${e.message}` }
      throw err
    }
    throw e
  } finally {
    clearTimeout(id)
  }
}



