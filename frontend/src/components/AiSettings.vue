<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import {
  aiStatus, fetchAiCatalog, fetchAiStatus, getAiBridge, refreshAiStatus,
  type AiProfile, type AiStatus,
} from '../utils/aiSettings'

const dialog = ref<HTMLDialogElement | null>(null)
const keyField = ref<HTMLInputElement | null>(null)
const keyEdited = ref(false)
const desktop = ref(false)
const busy = ref(false)
const notice = ref('')
const error = ref('')
const catalog = ref<AiProfile[]>([])
const vendor = ref('')
const profileId = ref('')
const model = ref('')
const customModel = ref(false)
const selected = ref<AiStatus | null>(null)
let selectionVersion = 0

const vendors = computed(() => [...new Set(catalog.value.map(item => item.vendor))])
const profiles = computed(() => catalog.value.filter(item => item.vendor === vendor.value))
const profile = computed(() => profiles.value.find(item => item.id === profileId.value))
const modelOptions = computed(() => profile.value?.models ?? [])
const statusLabel = computed(() => label(aiStatus.value))
const activeModelLabel = computed(() => {
  const status = aiStatus.value
  if (!status) return '状态未知'
  if (status.source === 'none') return '未配置'
  return status.model
})
const canVerify = computed(() => selected.value?.source !== 'none' && selected.value?.model === model.value && !keyEdited.value)

function label(status: AiStatus | null) {
  if (!status) return '状态未知'
  if (status.source === 'none') return '未配置'
  if (status.verified) return '已验证'
  return status.source === 'windows' ? '已保存' : '文件或环境变量'
}

function updateBridge() { desktop.value = Boolean(getAiBridge()?.configure_ai) }
function resetField() {
  if (keyField.value) keyField.value.value = ''
  keyEdited.value = false
}

async function chooseProfile(id: string) {
  const version = ++selectionVersion
  profileId.value = id
  selected.value = null
  resetField()
  notice.value = error.value = ''
  try {
    const state = await fetchAiStatus(id)
    if (version !== selectionVersion) return
    selected.value = state
    model.value = state.model
    customModel.value = !modelOptions.value.includes(state.model)
  } catch {
    if (version === selectionVersion) error.value = '无法读取所选套餐的配置。'
  }
}

function changeVendor(event: Event) {
  vendor.value = (event.target as HTMLSelectElement).value
  const first = profiles.value[0]
  if (first) void chooseProfile(first.id)
}

function changeModel(event: Event) {
  const value = (event.target as HTMLSelectElement).value
  customModel.value = value === ''
  model.value = value
}

async function open() {
  if (dialog.value?.open) return
  error.value = notice.value = ''
  dialog.value?.showModal()
  updateBridge()
  busy.value = true
  try {
    const [available] = await Promise.all([fetchAiCatalog(), refreshAiStatus()])
    catalog.value = available
    const active = catalog.value.find(item => item.id === aiStatus.value?.active_profile)
    if (active) {
      vendor.value = active.vendor
      await chooseProfile(active.id)
    }
  } catch { error.value = '无法读取 AI 配置状态。' }
  finally { busy.value = false }
}

async function act(action: 'save' | 'verify' | 'clear') {
  const bridge = getAiBridge()
  if (!bridge || busy.value || !profile.value || !selected.value) return
  const id = profile.value.id
  const key = action === 'save' ? keyField.value?.value.trim() ?? '' : ''
  if (action === 'save') resetField()
  busy.value = true
  notice.value = error.value = ''
  try {
    const result = action === 'save' ? await bridge.configure_ai(id, model.value, key)
      : action === 'verify' ? await bridge.verify_ai_model(id) : await bridge.clear_ai_key(id)
    if ('error' in result) { error.value = result.error; return }
    selected.value = result.status
    if (result.status.active_profile === id) aiStatus.value = result.status
    notice.value = {
      save: '已保存并启用该模型。', verify: '模型调用测试通过。', clear: '该套餐的桌面密钥已清除。',
    }[action]
  } catch { error.value = '操作失败，请重试。' }
  finally { busy.value = false }
}

onMounted(() => {
  updateBridge()
  window.addEventListener('pywebviewready', updateBridge)
  window.addEventListener('ampscope:ai-settings', open)
  void refreshAiStatus().catch(() => {})
})
onBeforeUnmount(() => {
  window.removeEventListener('pywebviewready', updateBridge)
  window.removeEventListener('ampscope:ai-settings', open)
})
</script>

<template>
  <button type="button" class="ai-config btn-secondary" @click="open">
    AI 配置 <span>{{ activeModelLabel }}</span>
  </button>
  <dialog ref="dialog" class="panel-card ai-dialog" aria-labelledby="ai-title" @close="resetField">
    <header>
      <h2 id="ai-title" class="panel-title">AI 模型配置</h2>
      <button type="button" class="btn-secondary" @click="dialog?.close()">关闭</button>
    </header>
    <p v-if="aiStatus" class="active-model">
      当前模型
      <strong v-if="aiStatus.source !== 'none'">{{ aiStatus.model }}</strong>
      <span v-else>未配置（当前为占位模式）</span>
      <template v-if="aiStatus.source !== 'none'"> · {{ statusLabel }}</template>
    </p>
    <form v-if="desktop && catalog.length" @submit.prevent="act('save')">
      <fieldset :disabled="busy">
        <div class="profile-fields">
          <label for="ai-vendor">供应商</label>
          <select id="ai-vendor" :value="vendor" @change="changeVendor">
            <option v-for="item in vendors" :key="item" :value="item">{{ item }}</option>
          </select>
          <label for="ai-profile">套餐与地区</label>
          <select id="ai-profile" :value="profileId" @change="chooseProfile(($event.target as HTMLSelectElement).value)">
            <option v-for="item in profiles" :key="item.id" :value="item.id">{{ item.label }}</option>
          </select>
        </div>
        <p v-if="profile" class="endpoint"><code>{{ profile.base_url }}</code></p>
        <p v-if="profile?.subscription" class="muted-tip">请使用此套餐专用 Key。能否调用及可选模型以供应商的套餐权限为准。</p>
        <p v-if="selected?.endpoint_override" class="muted-tip">当前配置文件使用了自定义服务地址。通过此界面保存的 Key 使用上方官方地址。</p>
        <label for="ai-model">模型</label>
        <select id="ai-model" :value="customModel ? '' : model" @change="changeModel">
          <option v-for="item in modelOptions" :key="item" :value="item">{{ item }}</option>
          <option value="">手动输入模型 ID</option>
        </select>
        <input v-if="customModel" v-model.trim="model" aria-label="手动输入模型 ID" maxlength="96" spellcheck="false" required />
        <label for="ai-key">API Key <small>· {{ label(selected) }}</small></label>
        <input id="ai-key" ref="keyField" type="password" autocomplete="off" spellcheck="false" maxlength="512" placeholder="留空保留此套餐的现有密钥" @input="keyEdited = true" />
        <div class="actions">
          <button type="submit" class="btn-primary" :disabled="!selected || !model">保存并启用</button>
          <button type="button" class="btn-secondary" :disabled="!canVerify" @click="act('verify')">测试模型</button>
          <button type="button" class="btn-secondary" :disabled="selected?.source !== 'windows'" @click="act('clear')">清除此套餐密钥</button>
        </div>
      </fieldset>
      <p class="muted-tip">密钥按套餐保存到 Windows 凭据管理器。测试只发送一条简短消息，可能消耗少量额度。</p>
    </form>
    <p v-else-if="!desktop">在桌面版管理供应商和密钥。开发环境可通过本地 <code>.env</code> 配置 Kimi 开放平台。</p>
    <p v-if="busy" role="status">正在处理…</p>
    <p v-if="notice" role="status">{{ notice }}</p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
  </dialog>
</template>

<style scoped>
.ai-config { display: inline-flex; align-items: center; gap: 7px; border-color: var(--as-border-strong); white-space: nowrap; }
.ai-config span { display: inline-flex; align-items: center; gap: 5px; color: var(--as-muted); font-size: .72rem; }
.ai-dialog { width: min(510px, calc(100% - 28px)); max-height: calc(100dvh - 32px); color: var(--as-text); padding: 20px; border-radius: 12px; }
.ai-dialog[open] { animation: dialog-in 0.2s var(--as-ease-out) both; }
@keyframes dialog-in {
  from { opacity: 0; transform: translateY(6px); }
  to { opacity: 1; transform: translateY(0); }
}
.ai-dialog::backdrop { background: #080d0dcc; animation: fade-in-soft 0.2s ease both; }
header, .actions { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
.panel-title { margin: 0; }
.active-model { padding-bottom: 10px; border-bottom: 1px solid var(--as-border); }
.active-model strong, code { overflow-wrap: anywhere; }
fieldset { display: grid; gap: 7px; border: 0; padding: 0; margin: 0; min-width: 0; }
.profile-fields { display: grid; grid-template-columns: 1fr 1fr; gap: 7px 10px; }
.profile-fields label { grid-row: 1; }
input, select { width: 100%; min-width: 0; padding: 8px; color: var(--as-text); background: var(--as-input-bg); border: 1px solid var(--as-border-strong); border-radius: 8px; transition: border-color .25s ease, box-shadow .25s ease; }
input:focus, select:focus { border-color: color-mix(in srgb, var(--as-accent-soft) 55%, transparent); box-shadow: 0 0 0 3px color-mix(in srgb, var(--as-accent) 13%, transparent); outline: none; }
small, .endpoint { color: var(--as-muted); }
.endpoint, fieldset .muted-tip { margin: 0; }
.actions { justify-content: flex-start; margin-top: 7px; }
.error { color: #ff998b; }
</style>
