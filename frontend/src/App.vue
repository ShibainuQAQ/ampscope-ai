<script setup lang="ts">
import { runtime } from './utils/runtime'
import { ref } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import AiSettings from './components/AiSettings.vue'
import { useSessionStore } from './stores/session'
import { toggleUiTheme, uiTheme } from './utils/theme'

const router = useRouter()
const route = useRoute()
const store = useSessionStore()
const picker = ref<HTMLInputElement | null>(null)
const samples = [
  { file: 'normal', label: '正常放大' },
  { file: 'saturation_clip', label: '饱和削顶' },
  { file: 'cutoff_clip', label: '截止削底' },
  { file: 'crossover', label: '交越失真' },
]
const sampleLoading = ref(false)
const openError = ref('')

async function openCsv(file: File) {
  openError.value = ''
  await router.push('/')
  await store.handleUpload(file)
}

function onPick(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (file) void openCsv(file)
}

async function loadSample(event: Event) {
  const select = event.target as HTMLSelectElement
  const sample = samples.find(({ file }) => file === select.value)
  select.value = ''
  if (!sample || sampleLoading.value) return
  sampleLoading.value = true
  openError.value = ''
  try {
    const response = await fetch(`/samples/${sample.file}.csv`)
    if (!response.ok) throw new Error('样本文件不可用')
    await openCsv(new File([await response.blob()], `${sample.file}.csv`, { type: 'text/csv' }))
    if (!store.uploadError && store.fileId) await store.applyMapping()
  } catch {
    openError.value = '无法载入样本。请确认本地服务可用后重试。'
  } finally {
    sampleLoading.value = false
  }
}
</script>

<template>
  <div class="app-container">
    <header class="top-nav">
      <RouterLink to="/" class="brand">
        <img class="brand-logo" src="/ampscope-logo.png" alt="" width="28" height="28" />
        <span class="brand-name">AmpScope</span>
        <span class="brand-tag">AI</span>
      </RouterLink>
      <nav class="nav-links" aria-label="工作区">
        <RouterLink to="/" class="nav-link" exact-active-class="router-link-active">工作台</RouterLink>
        <RouterLink to="/history" class="nav-link">诊断历史</RouterLink>
      </nav>
      <div class="tools">
        <input ref="picker" type="file" accept=".csv,text/csv" hidden @change="onPick" />
        <button
          class="btn-primary open-btn"
          :disabled="store.uploading || sampleLoading"
          @click="picker?.click()"
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
            <polyline points="17 8 12 3 7 8" />
            <line x1="12" y1="3" x2="12" y2="15" />
          </svg>
          {{ runtime?.cloud ? '上传 CSV' : '打开 CSV' }}
        </button>
        <select
          class="sample-picker"
          aria-label="载入样本"
          :disabled="store.uploading || sampleLoading"
          @change="loadSample"
        >
          <option value="">{{ sampleLoading ? '正在载入…' : '示例波形' }}</option>
          <option v-for="sample in samples" :key="sample.file" :value="sample.file">
            {{ sample.label }}
          </option>
        </select>
        <AiSettings />
        <button
          type="button"
          class="theme-toggle"
          :title="uiTheme === 'parchment' ? '切换到深色' : '切换到浅色'"
          @click="toggleUiTheme"
        >
          <svg v-if="uiTheme === 'parchment'" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
          </svg>
          <svg v-else width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <circle cx="12" cy="12" r="4" />
            <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
          </svg>
          {{ uiTheme === 'parchment' ? '深色' : '浅色' }}
        </button>
      </div>
    </header>
    <main class="main-content">
      <p v-if="openError" class="error-banner open-error" role="alert">{{ openError }}</p>
      <RouterView v-slot="{ Component }">
        <Transition name="page" mode="out-in">
          <component :is="Component" :key="route.path" />
        </Transition>
      </RouterView>
    </main>
  </div>
</template>

<style scoped>
.app-container {
  min-height: 100dvh;
}
.top-nav {
  position: sticky;
  top: 0;
  z-index: 50;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px 20px;
  height: 56px;
  padding: 0 clamp(12px, 2vw, 28px);
  background: var(--as-nav-bg);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border-bottom: 1px solid var(--as-border);
}
.brand {
  display: flex;
  align-items: center;
  gap: 8px;
  text-decoration: none;
  white-space: nowrap;
}
.brand-logo {
  flex: none;
  width: 28px;
  height: 28px;
  border-radius: 8px;
  display: block;
}
.brand-name {
  font-family: var(--as-serif);
  font-size: 17px;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--as-text);
}
.brand-tag {
  font: 500 9px var(--as-mono);
  letter-spacing: 0.14em;
  color: var(--as-muted);
  transform: translateY(-4px);
}
.nav-links,
.tools {
  display: flex;
  align-items: center;
  gap: 4px;
}
.tools {
  margin-left: auto;
  gap: 8px;
}
.nav-link {
  position: relative;
  padding: 6px 10px;
  color: var(--as-muted);
  text-decoration: none;
  font-size: 13px;
  border-radius: 7px;
  transition: color 0.18s ease, background-color 0.18s ease;
}
.nav-link:hover {
  color: var(--as-text);
}
.nav-link.router-link-active {
  color: var(--as-text);
  background: var(--as-accent-faint);
}
.nav-link.router-link-active::after {
  content: '';
  position: absolute;
  bottom: 2px;
  left: 10px;
  right: 10px;
  height: 2px;
  border-radius: 2px;
  background: var(--as-accent);
}
.open-btn {
  padding: 0.44rem 0.9rem;
  font-size: 13px;
}
.sample-picker,
.theme-toggle {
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
  transition: border-color 0.18s ease, color 0.18s ease, background-color 0.18s ease;
}
.sample-picker:hover,
.theme-toggle:hover {
  color: var(--as-text);
  border-color: var(--as-muted);
}
.main-content {
  padding: clamp(12px, 1.6vw, 24px) clamp(12px, 2vw, 28px) 32px;
}
.open-error {
  max-width: 1520px;
  margin: 0 auto 12px;
  padding: 0.55rem 0.8rem;
  font-size: 0.84rem;
}
@media (max-width: 720px) {
  .top-nav {
    height: auto;
    padding-top: 8px;
    padding-bottom: 8px;
  }
  .tools {
    margin-left: 0;
  }
}
</style>
