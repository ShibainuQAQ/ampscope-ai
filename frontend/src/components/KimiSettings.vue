<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { getKimiBridge, kimiStatus, refreshKimiStatus } from '../utils/kimiSettings'

const dialog = ref<HTMLDialogElement | null>(null)
const keyField = ref<HTMLInputElement | null>(null)
const desktop = ref(false)
const busy = ref(false)
const notice = ref('')
const error = ref('')

const statusLabel = computed(() => {
  if (!kimiStatus.value) return '状态未知'
  if (kimiStatus.value.source === 'none') return '未配置'
  if (kimiStatus.value.verified) return '已验证'
  return kimiStatus.value.source === 'windows' ? '已保存' : '文件或环境变量'
})

function updateBridge() { desktop.value = Boolean(getKimiBridge()?.save_kimi_key) }

async function open() {
  if (!dialog.value?.open) {
    error.value = notice.value = ''
    dialog.value?.showModal()
  }
  updateBridge()
  try { await refreshKimiStatus() } catch { error.value = '无法读取 AI 配置状态。' }
}

function resetField() { if (keyField.value) keyField.value.value = '' }

async function act(action: 'save' | 'verify' | 'clear') {
  const bridge = getKimiBridge()
  if (!bridge || busy.value) return
  error.value = notice.value = ''
  const key = action === 'save' ? keyField.value?.value.trim() ?? '' : ''
  if (action === 'save' && !key) {
    error.value = '请输入 API Key。'
    keyField.value?.focus()
    return
  }
  resetField()
  busy.value = true
  try {
    const result = action === 'save' ? await bridge.save_kimi_key(key)
      : action === 'verify' ? await bridge.verify_kimi_key() : await bridge.clear_kimi_key()
    if ('error' in result) {
      error.value = result.error
      return
    }
    kimiStatus.value = result.status
    notice.value = { save: '密钥已保存。', verify: 'Kimi 鉴权通过。', clear: '桌面密钥已清除。' }[action]
  } catch {
    error.value = '操作失败，请重试。'
  } finally {
    busy.value = false
  }
}

onMounted(() => {
  updateBridge()
  window.addEventListener('pywebviewready', updateBridge)
  window.addEventListener('ampscope:ai-settings', open)
  void refreshKimiStatus().catch(() => {})
})
onBeforeUnmount(() => {
  window.removeEventListener('pywebviewready', updateBridge)
  window.removeEventListener('ampscope:ai-settings', open)
})
</script>

<template>
  <button type="button" class="ai-config btn-secondary" @click="open">
    AI 配置 <span>{{ statusLabel }}</span>
  </button>
  <dialog ref="dialog" class="panel-card kimi-dialog" aria-labelledby="kimi-title" @close="resetField">
    <header>
      <h2 id="kimi-title" class="panel-title">配置 Kimi</h2>
      <button type="button" class="btn-secondary" @click="dialog?.close()">关闭</button>
    </header>
    <p>当前状态：{{ statusLabel }}<template v-if="kimiStatus?.source === 'environment' && kimiStatus.verified"> · 文件或环境变量</template></p>
    <form v-if="desktop" @submit.prevent="act('save')">
      <label for="kimi-key">Kimi API Key</label>
      <input id="kimi-key" ref="keyField" type="password" autocomplete="off" spellcheck="false" maxlength="512" />
      <p class="muted-tip">在 Windows 凭据管理器中保存。重新打开此窗口时只显示配置状态。</p>
      <div class="actions">
        <button type="submit" class="btn-primary" :disabled="busy">保存</button>
        <button type="button" class="btn-secondary" :disabled="busy || !kimiStatus || kimiStatus.source === 'none'" @click="act('verify')">测试连接</button>
        <button type="button" class="btn-secondary" :disabled="busy || kimiStatus?.source !== 'windows'" @click="act('clear')">清除桌面密钥</button>
      </div>
    </form>
    <p v-else>在桌面版保存密钥，或在后端的本地 <code>.env</code> 中设置 <code>MOONSHOT_API_KEY</code> 后重启服务。</p>
    <p v-if="busy" role="status">正在处理…</p>
    <p v-if="notice" role="status">{{ notice }}</p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
  </dialog>
</template>

<style scoped>
.ai-config { display: inline-flex; align-items: center; gap: 7px; border-color: var(--as-accent); white-space: nowrap; }
.ai-config span { color: var(--as-accent-soft); font-size: .72rem; }
.kimi-dialog { width: min(440px, calc(100% - 28px)); color: var(--as-text); padding: 20px; }
.kimi-dialog::backdrop { background: #080d0dc0; }
header, .actions { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
.panel-title { margin: 0; }
input { display: block; width: 100%; padding: 8px; margin-top: 5px; color: var(--as-text); background: var(--as-input-bg); border: 1px solid var(--as-border-strong); border-radius: 5px; }
.actions { justify-content: flex-start; }
.error { color: #ff998b; }
</style>
