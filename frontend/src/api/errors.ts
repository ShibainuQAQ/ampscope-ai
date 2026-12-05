import axios from 'axios'

interface DetailItem {
  msg?: string
}

const ERROR_TRANSLATIONS: Array<{ match: RegExp; zh: string }> = [
  {
    match: /status code 50[234]|Bad Gateway|Service Unavailable|Gateway Timeout/i,
    zh: '后端服务暂时不可用，请确认 uvicorn 已在 8000 端口启动',
  },
  { match: /History record \d+ not found/i, zh: '历史记录不存在，可能已被删除' },
  { match: /LLM diagnosis failed/i, zh: 'AI 诊断服务调用失败，请检查网络或 API Key 后重试' },
  { match: /Missing mapped columns/i, zh: 'CSV 中找不到所映射的列' },
  { match: /No valid numeric samples/i, zh: '映射列中没有可用数值，请检查是否选错列' },
  {
    match: /increase strictly|strictly increasing/i,
    zh: '时间列必须严格递增（存在重复或倒序时间戳）',
  },
  { match: /at least 8 valid samples/i, zh: '选区内采样点不足 8 个，请扩大框选范围' },
  { match: /Only \.csv/i, zh: '仅支持 .csv 文件' },
  { match: /empty/i, zh: '上传的 CSV 为空' },
  { match: /Failed to parse CSV/i, zh: 'CSV 读取失败' },
  { match: /Uploaded file not found/i, zh: '服务器上找不到该文件，请重新上传' },
  { match: /timeout|timed out/i, zh: '请求超时，请稍后重试' },
]

/** Recursively extract a readable message from string / array / object payloads. */
export function readErrorDetail(data: unknown): string {
  if (typeof data === 'string') {
    const text = data.trim()
    if (!text) return ''
    if (text.startsWith('{') || text.startsWith('[')) {
      try {
        return readErrorDetail(JSON.parse(text) as unknown)
      } catch {
        return text
      }
    }
    return text
  }

  if (Array.isArray(data)) {
    return data
      .map((item: unknown) => (item as DetailItem)?.msg ?? '')
      .filter(Boolean)
      .join('；')
  }

  if (data !== null && typeof data === 'object' && 'detail' in data) {
    return readErrorDetail((data as { detail: unknown }).detail)
  }

  return ''
}

export function isNotFoundError(err: unknown): boolean {
  return axios.isAxiosError(err) && err.response?.status === 404
}

export function extractErrorMessage(err: unknown, fallback: string): string {
  if (axios.isAxiosError(err)) {
    if (!err.response) {
      return '无法连接后端服务，请确认 uvicorn 已在 8000 端口启动'
    }

    const data = err.response.data as unknown
    let raw = ''

    if (data instanceof Blob) {
      raw = err.message ?? ''
    } else {
      raw = readErrorDetail(data)
      if (!raw && err.message) {
        raw = err.message
      }
    }

    if (!raw) {
      return fallback
    }

    for (const rule of ERROR_TRANSLATIONS) {
      if (rule.match.test(raw)) {
        return `${rule.zh}（原文：${raw}）`
      }
    }

    return `${fallback}（原文：${raw}）`
  }

  if (err instanceof Error && err.message) {
    return `${fallback}（原文：${err.message}）`
  }

  return fallback
}
