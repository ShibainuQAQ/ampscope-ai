<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import {
  aiStatus, fetchAiCatalog, fetchAiStatus, getAiBridge, refreshAiStatus,
  type AiProfile, type AiProtocol, type AiStatus,
} from '../utils/aiSettings'

interface RequestTemplate {
  id: string
  label: string
  profileId: string
  baseUrl: string
  protocol: AiProtocol
  model: string
}

const REQUEST_TEMPLATES: RequestTemplate[] = [
  {
    id: 'opencode-free',
    label: 'OpenCode 本地 (8787)',
    profileId: 'opencode-free',
    baseUrl: 'http://127.0.0.1:8787/v1',
    protocol: 'openai',
    model: 'deepseek-v4.1-flash-free',
  },
  {
    id: 'opencode-openai',
    label: 'OpenCode OpenAI',
    profileId: 'opencode-openai',
    baseUrl: 'https://opencode.ai/zen/v1',
    protocol: 'openai',
    model: 'deepseek-v4.1-flash',
  },
  {
    id: 'opencode-anthropic',
    label: 'OpenCode Anthropic',
    profileId: 'opencode-anthropic',
    baseUrl: 'https://opencode.ai/zen',
    protocol: 'anthropic',
    model: 'claude-sonnet-4-6',
  },
  {
    id: 'opencode-google',
    label: 'OpenCode Google',
    profileId: 'opencode-google',
    baseUrl: 'https://opencode.ai/zen/v1',
    protocol: 'google-generative-ai',
    model: 'gemini-3.5-flash',
  },
  {
    id: 'opencode-responses',
    label: 'OpenCode Responses',
    profileId: 'opencode-responses',
    baseUrl: 'https://opencode.ai/zen/v1',
    protocol: 'openai-responses',
    model: 'gpt-5',
  },
  {
    id: 'custom',
    label: '自定义 API',
    profileId: 'custom',
    baseUrl: 'https://api.openai.com/v1',
    protocol: 'openai',
    model: '',
  },
]

const PROTOCOL_OPTIONS: Array<{ value: AiProtocol; label: string }> = [
  { value: 'openai', label: 'OpenAI Chat (openai-completions)' },
  { value: 'openai-responses', label: 'OpenAI Responses (openai-responses)' },
  { value: 'anthropic', label: 'Anthropic Messages (anthropic-messages)' },
  { value: 'google-generative-ai', label: 'Google Gemini (google-generative-ai)' },
]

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
const baseUrl = ref('')
const protocol = ref<AiProtocol>('openai')
const customModel = ref(false)
const selected = ref<AiStatus | null>(null)
let selectionVersion = 0

const vendors = computed(() => [...new Set(catalog.value.map(item => item.vendor))])
const profiles = computed(() => catalog.value.filter(item => item.vendor === vendor.value))
const profile = computed(() => profiles.value.find(item => item.id === profileId.value))
const modelOptions = computed(() => profile.value?.models ?? [])
const normalizedBaseUrl = computed(() => baseUrl.value.trim().replace(/\/+$/, ''))
const selectedDefaultUrl = computed(() => (profile.value?.base_url ?? '').trim().replace(/\/+$/, ''))
const endpointModified = computed(
  () => Boolean(profile.value) && normalizedBaseUrl.value !== '' && normalizedBaseUrl.value !== selectedDefaultUrl.value,
)
const isLocalEndpoint = computed(
  () => /^https?:\/\/(127\.0\.0\.1|localhost|\[::1\])(:|\/|$)/i.test(normalizedBaseUrl.value || selectedDefaultUrl.value),
)
const previewEndpoint = computed(() => {
  const base = normalizedBaseUrl.value || selectedDefaultUrl.value || 'https://opencode.ai/zen/v1'
  if (protocol.value === 'anthropic') {
    return base.endsWith('/v1') || base.endsWith('/inference/anthropic') ? `${base}/messages` : `${base}/v1/messages`
  }
  if (protocol.value === 'google-generative-ai') {
    return `${base}/models/${model.value || '{model}'}:generateContent`
  }
  return protocol.value === 'openai-responses' ? `${base}/responses` : `${base}/chat/completions`
})
const statusLabel = computed(() => label(aiStatus.value))
const activeModelLabel = computed(() => {
  const status = aiStatus.value
  if (!status) return '状态未知'
  if (status.source === 'none') return '未配置'
  return status.model
})
const canVerify = computed(
  () =>
    selected.value?.source !== 'none'
    && selected.value?.model === model.value
    && (selected.value?.base_url ?? '').replace(/\/+$/, '') === normalizedBaseUrl.value
    && selected.value?.protocol === protocol.value
    && !keyEdited.value,
)

function label(status: AiStatus | null) {
  if (!status) return '状态未知'
  if (status.source === 'none') return '未配置'
  if (status.source === 'session') return status.verified ? '本次会话已验证' : '仅本次会话'
  if (status.verified) return '已验证'
  if (status.source === 'local') return '本地反代'
  return ['windows', 'keychain', 'secret-service', 'session'].includes(status.source) ? '已保存' : '文件或环境变量'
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
    baseUrl.value = state.base_url
    protocol.value = state.protocol
    customModel.value = !modelOptions.value.includes(state.model)
  } catch {
    if (version === selectionVersion) error.value = '无法读取所选套餐的配置。'
  }
}

async function applyTemplate(tpl: RequestTemplate) {
  const target = catalog.value.find(item => item.id === tpl.profileId)
  if (!target) return
  vendor.value = target.vendor
  await chooseProfile(target.id)
  if (profileId.value !== target.id) return
  if (tpl.id === 'custom' && selected.value?.endpoint_override) {
    baseUrl.value = selected.value.base_url
  } else {
    baseUrl.value = tpl.baseUrl
  }
  protocol.value = tpl.protocol
  if (tpl.model) {
    model.value = tpl.model
    customModel.value = !target.models.includes(tpl.model)
  }
  notice.value = `已套用模板「${tpl.label}」，核对参数后点击「保存并启用」即可生效。`
}

function restoreDefaultEndpoint() {
  if (!profile.value) return
  baseUrl.value = profile.value.base_url
  protocol.value = profile.value.protocol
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
    const result = action === 'save'
      ? await bridge.configure_ai(id, model.value, key, normalizedBaseUrl.value, protocol.value)
      : action === 'verify'
        ? await bridge.verify_ai_model(id)
        : await bridge.clear_ai_key(id)
    if ('error' in result) { error.value = result.error; return }
    selected.value = result.status
    baseUrl.value = result.status.base_url
    protocol.value = result.status.protocol
    model.value = result.status.model
    customModel.value = !modelOptions.value.includes(result.status.model)
    if (result.status.active_profile === id) aiStatus.value = result.status
    notice.value = {
      save: '已保存并启用该配置。', verify: '模型调用测试通过。', clear: '该套餐的桌面密钥已清除。',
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
  <button type="button" class="ai-config" @click="open">
    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <rect x="4" y="4" width="16" height="16" rx="2" />
      <rect x="9" y="9" width="6" height="6" />
      <path d="M9 1v3M15 1v3M9 20v3M15 20v3M1 9h3M1 15h3M20 9h3M20 15h3" />
    </svg>
    配置模型 <span>{{ activeModelLabel }}</span>
  </button>
  <dialog ref="dialog" class="panel-card ai-dialog" aria-labelledby="ai-title" @close="resetField">
    <header>
      <h2 id="ai-title" class="panel-title">AI 模型与接口配置</h2>
      <button type="button" class="btn-secondary" @click="dialog?.close()">关闭</button>
    </header>
    <p v-if="aiStatus" class="active-model">
      当前模型
      <strong v-if="aiStatus.source !== 'none'">{{ aiStatus.model }}</strong>
      <span v-else>未配置（当前为占位模式）</span>
      <template v-if="aiStatus.source !== 'none'"> · {{ statusLabel }}</template>
      <small v-if="aiStatus.endpoint_override" class="override-badge">自定义地址</small>
    </p>
    <form v-if="desktop && catalog.length" @submit.prevent="act('save')">
      <fieldset :disabled="busy">
        <div class="template-strip">
          <span class="template-heading">OpenCode / 自定义请求模板</span>
          <div class="template-pills">
            <button
              v-for="tpl in REQUEST_TEMPLATES"
              :key="tpl.id"
              type="button"
              class="btn-secondary template-pill"
              :class="{ active: profileId === tpl.profileId && protocol === tpl.protocol }"
              @click="applyTemplate(tpl)"
            >
              {{ tpl.label }}
            </button>
          </div>
        </div>

        <div class="profile-fields">
          <label for="ai-vendor">供应商</label>
          <select id="ai-vendor" :value="vendor" @change="changeVendor">
            <option v-for="item in vendors" :key="item" :value="item">{{ item }}</option>
          </select>
          <label for="ai-profile">套餐与通道</label>
          <select id="ai-profile" :value="profileId" @change="chooseProfile(($event.target as HTMLSelectElement).value)">
            <option v-for="item in profiles" :key="item.id" :value="item.id">{{ item.label }}</option>
          </select>
        </div>

        <div class="endpoint-editor">
          <div class="endpoint-head">
            <label for="ai-base-url">请求地址 (Base URL)</label>
            <button
              v-if="endpointModified || (selected && protocol !== profile?.protocol)"
              type="button"
              class="reset-link"
              @click="restoreDefaultEndpoint"
            >
              恢复默认
            </button>
          </div>
          <input
            id="ai-base-url"
            v-model.trim="baseUrl"
            type="url"
            spellcheck="false"
            maxlength="256"
            placeholder="https://api.example.com/v1 或 http://127.0.0.1:8787/v1"
            required
          />
          <label for="ai-protocol">请求协议 (API 格式)</label>
          <select id="ai-protocol" v-model="protocol">
            <option v-for="item in PROTOCOL_OPTIONS" :key="item.value" :value="item.value">
              {{ item.label }}
            </option>
          </select>
          <p class="endpoint">实际请求：<code>POST {{ previewEndpoint }}</code></p>
        </div>

        <p v-if="profile?.subscription" class="muted-tip">请使用此套餐专用 Key。能否调用及可选模型以供应商的套餐权限为准。</p>

        <label for="ai-model">模型</label>
        <select id="ai-model" :value="customModel ? '' : model" @change="changeModel">
          <option v-for="item in modelOptions" :key="item" :value="item">{{ item }}</option>
          <option value="">手动输入模型 ID</option>
        </select>
        <input v-if="customModel" v-model.trim="model" aria-label="手动输入模型 ID" maxlength="96" spellcheck="false" placeholder="输入模型 ID，如 deepseek-v4.1-flash-free" required />
        <label for="ai-key">API Key <small>· {{ label(selected) }}</small></label>
        <input
          id="ai-key"
          ref="keyField"
          type="password"
          autocomplete="off"
          spellcheck="false"
          maxlength="512"
          :placeholder="isLocalEndpoint ? '本机 OpenCode 反代可留空（或填写任意本地密钥）' : '留空保留此套餐的现有密钥'"
          @input="keyEdited = true"
        />
        <div class="actions">
          <button type="submit" class="btn-primary" :disabled="!selected || !model || !normalizedBaseUrl">保存并启用</button>
          <button type="button" class="btn-secondary" :disabled="!canVerify" @click="act('verify')">测试模型</button>
          <button type="button" class="btn-secondary" :disabled="!['windows', 'keychain', 'secret-service', 'session'].includes(selected?.source ?? '')" @click="act('clear')">清除此套餐密钥</button>
        </div>
      </fieldset>
      <p class="muted-tip">密钥按套餐保存到系统凭据管理器、钥匙串或 Secret Service。Linux 无可用钥匙串时仅在本次会话保留；远程接口强制 HTTPS，仅本机环回地址支持 HTTP 与免密调用。</p>
    </form>
    <p v-else-if="!desktop">在桌面版管理供应商、自定义请求地址与 OpenCode 模板。开发环境可通过本地 <code>.env</code> 配置。</p>
    <p v-if="busy" role="status">正在处理…</p>
    <p v-if="notice" role="status">{{ notice }}</p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
  </dialog>
</template>

<style scoped>
.ai-config {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 0.4rem 0.7rem;
  font-family: var(--as-sans);
  font-size: 13px;
  color: var(--as-text-sec);
  background: var(--as-input-bg);
  border: 1px solid var(--as-border-strong);
  border-radius: var(--as-radius-sm);
  cursor: pointer;
  white-space: nowrap;
  transition: border-color 0.18s ease, color 0.18s ease, background-color 0.18s ease;
}
.ai-config:hover {
  color: var(--as-text);
  border-color: var(--as-muted);
}
.ai-config span { display: inline-flex; align-items: center; gap: 5px; color: var(--as-muted); font-size: .72rem; max-width: 130px; overflow: hidden; text-overflow: ellipsis; }
.ai-dialog { width: min(590px, calc(100% - 28px)); max-height: calc(100dvh - 32px); color: var(--as-text); padding: 22px; border: 1px solid var(--as-border-strong); border-radius: var(--as-radius); box-shadow: 0 18px 50px rgba(0, 0, 0, 0.28); }
.ai-dialog[open] { animation: dialog-in 0.2s var(--as-ease-out) both; }
@keyframes dialog-in {
  from { opacity: 0; transform: translateY(6px); }
  to { opacity: 1; transform: translateY(0); }
}
.ai-dialog::backdrop { background: rgba(18, 15, 12, 0.55); animation: fade-in-soft 0.2s ease both; }
header, .actions { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
.panel-title { margin: 0; }
.active-model { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; padding-bottom: 10px; border-bottom: 1px solid var(--as-border); }
.active-model strong, code { overflow-wrap: anywhere; }
.override-badge {
  font-size: 0.7rem;
  padding: 1px 6px;
  border-radius: 4px;
  border: 1px solid var(--as-border-strong);
  background: var(--as-input-bg);
  color: var(--as-accent-soft);
}
fieldset { display: grid; gap: 8px; border: 0; padding: 0; margin: 0; min-width: 0; }
.template-strip { display: flex; flex-direction: column; gap: 6px; padding: 8px 10px; border: 1px solid var(--as-border); border-radius: 8px; background: var(--as-sub-bg); }
.template-heading { font-size: 0.76rem; color: var(--as-muted); font-weight: 500; }
.template-pills { display: flex; flex-wrap: wrap; gap: 6px; }
.template-pill { padding: 4px 9px; font-size: 0.76rem; border-radius: 6px; }
.template-pill.active { border-color: var(--as-accent-soft); color: var(--as-text); }
.profile-fields { display: grid; grid-template-columns: 1fr 1fr; gap: 7px 10px; }
.profile-fields label { grid-row: 1; }
.endpoint-editor { display: grid; gap: 6px; padding: 10px; border: 1px solid var(--as-border); border-radius: 8px; background: var(--as-sub-bg); }
.endpoint-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.reset-link { background: transparent; border: 0; padding: 0; color: var(--as-accent-soft); font-size: 0.76rem; cursor: pointer; text-decoration: underline; text-underline-offset: 2px; }
input, select { width: 100%; min-width: 0; padding: 8px; color: var(--as-text); background: var(--as-input-bg); border: 1px solid var(--as-border-strong); border-radius: 8px; transition: border-color .25s ease, box-shadow .25s ease; }
input:focus, select:focus { border-color: color-mix(in srgb, var(--as-accent-soft) 55%, transparent); box-shadow: 0 0 0 3px color-mix(in srgb, var(--as-accent) 13%, transparent); outline: none; }
small, .endpoint { color: var(--as-muted); font-size: 0.76rem; }
.endpoint, fieldset .muted-tip { margin: 0; }
.actions { justify-content: flex-start; margin-top: 10px; }
.error { color: var(--as-danger-text); }
</style>
