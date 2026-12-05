import { ref } from 'vue'

interface KimiStatus {
  source: 'none' | 'windows' | 'environment'
  verified: boolean
}

type BridgeResult = { status: KimiStatus } | { error: string }

interface KimiBridge {
  save_kimi_key(key: string): Promise<BridgeResult>
  clear_kimi_key(): Promise<BridgeResult>
  verify_kimi_key(): Promise<BridgeResult>
}

export const kimiStatus = ref<KimiStatus | null>(null)

export function getKimiBridge(): KimiBridge | undefined {
  return (window as Window & { pywebview?: { api?: KimiBridge } }).pywebview?.api
}

export async function refreshKimiStatus() {
  const response = await fetch('/api/ai/status', { cache: 'no-store' })
  if (!response.ok) throw new Error('无法读取 AI 配置状态。')
  kimiStatus.value = await response.json() as KimiStatus
}

export function openKimiSettings() {
  window.dispatchEvent(new Event('ampscope:ai-settings'))
}
