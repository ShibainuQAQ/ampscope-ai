import { ref } from 'vue'

export type AiProtocol = 'openai' | 'openai-responses' | 'anthropic' | 'google-generative-ai'

export interface AiProfile {
  id: string
  vendor: string
  label: string
  base_url: string
  models: string[]
  protocol: AiProtocol
  subscription: boolean
  key_optional?: boolean
}

export interface AiStatus {
  profile: string
  active_profile: string
  model: string
  source: 'none' | 'windows' | 'keychain' | 'secret-service' | 'session' | 'environment' | 'local'
  base_url: string
  default_base_url: string
  protocol: AiProtocol
  key_optional: boolean
  verified: boolean
  endpoint_override: boolean
}

type BridgeResult = { status: AiStatus } | { error: string }

interface AiBridge {
  configure_ai(
    profile: string,
    model: string,
    key: string,
    baseUrl?: string,
    protocol?: AiProtocol,
  ): Promise<BridgeResult>
  clear_ai_key(profile: string): Promise<BridgeResult>
  verify_ai_model(profile: string): Promise<BridgeResult>
}

export const aiStatus = ref<AiStatus | null>(null)

export function getAiBridge(): AiBridge | undefined {
  return (window as Window & { pywebview?: { api?: AiBridge } }).pywebview?.api
}

async function fetchJson<T>(url: string): Promise<T> {
  const response = await fetch(url, { cache: 'no-store' })
  if (!response.ok) throw new Error('无法读取 AI 配置。')
  return await response.json() as T
}

export function fetchAiCatalog() { return fetchJson<AiProfile[]>('/api/ai/catalog') }

export function fetchAiStatus(profile?: string) {
  return fetchJson<AiStatus>(profile ? `/api/ai/status?${new URLSearchParams({ profile })}` : '/api/ai/status')
}

export async function refreshAiStatus() { aiStatus.value = await fetchAiStatus() }

export function openAiSettings() { window.dispatchEvent(new Event('ampscope:ai-settings')) }
