import { ref } from 'vue'

export const runtime = ref<{ cloud: boolean; hours: number } | null>(null)

export async function loadRuntime() {
  try {
    const response = await fetch('/api/runtime')
    if (!response.ok) return
    const data = await response.json()
    if (typeof data.cloud === 'boolean') runtime.value = data
  } catch {
    // Upload retries discovery before sending any data.
  }
}

void loadRuntime()
