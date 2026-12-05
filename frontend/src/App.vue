<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { RouterLink, RouterView, useRouter } from 'vue-router'
import FrostOverlay from './components/FrostOverlay.vue'
import MascotStage from './components/MascotStage.vue'
import PointerHalo from './components/PointerHalo.vue'
import { useSessionStore } from './stores/session'
import { cycleFrostMode, frostMode, mascotsEnabled, toggleMascots, toggleUiTheme, uiTheme } from './utils/theme'

const router = useRouter()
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
const entering = ref(true)
let entryTimer = 0
onMounted(() => { entryTimer = window.setTimeout(() => { entering.value = false }, 630) })
onBeforeUnmount(() => window.clearTimeout(entryTimer))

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
  <div class="app-container" :class="{ 'is-entering': entering }">
    <PointerHalo />
    <FrostOverlay v-if="frostMode !== 'off'" :mode="frostMode" :theme="uiTheme" />
    <MascotStage v-if="mascotsEnabled" :enabled="mascotsEnabled" />
    <header class="top-nav">
      <RouterLink to="/" class="brand icon-control">
        <img class="motion-icon" src="/ampscope-logo.png" alt="" width="40" height="40" />
        <span>AmpScope <small>AI</small></span>
      </RouterLink>
      <nav class="nav-links" aria-label="工作区">
        <RouterLink to="/" class="nav-link">工作台</RouterLink>
        <RouterLink to="/history" class="nav-link">诊断历史</RouterLink>
      </nav>
      <div class="tools">
        <input ref="picker" type="file" accept=".csv,text/csv" hidden @change="onPick" />
        <button class="btn-primary icon-control" :disabled="store.uploading || sampleLoading" @click="picker?.click()">
          <span class="motion-icon folder-icon" aria-hidden="true" />打开 CSV
        </button>
        <select class="sample-picker" aria-label="载入样本" :disabled="store.uploading || sampleLoading" @change="loadSample">
          <option value="">{{ sampleLoading ? '正在载入…' : '载入样本' }}</option>
          <option v-for="sample in samples" :key="sample.file" :value="sample.file">{{ sample.label }}</option>
        </select>
        <details class="settings">
          <summary>外观</summary>
          <div class="settings-menu">
            <button class="btn-secondary" @click="toggleUiTheme">配色 · {{ uiTheme === 'claude' ? '石墨' : '深蓝' }}</button>
            <button class="btn-secondary" @click="toggleMascots">桌宠 · {{ mascotsEnabled ? '开启' : '关闭' }}</button>
            <button class="btn-secondary" @click="cycleFrostMode">结霜 · {{ { full: '全界面', frame: '外框', off: '关闭' }[frostMode] }}</button>
          </div>
        </details>
      </div>
    </header>
    <main class="main-content">
      <p v-if="openError" class="open-error" role="alert">{{ openError }}</p>
      <RouterView />
    </main>
  </div>
</template>

<style scoped>
.app-container { min-height: 100dvh; }
.top-nav { position: sticky; top: 0; z-index: 50; display: flex; align-items: center; flex-wrap: wrap; gap: 8px 24px; min-height: 65px; padding: 6px clamp(12px, 2vw, 28px); background: var(--as-nav-bg); border-bottom: 1px solid var(--as-border); }
.brand { display: flex; align-items: center; gap: 4px; color: var(--as-text); font-size: 18px; font-weight: 650; letter-spacing: -.04em; text-decoration: none; white-space: nowrap; }
.icon-control.btn-primary { display: inline-flex; align-items: center; gap: 8px; }
.folder-icon { position: relative; width: 14px; height: 10px; margin-top: 3px; border: 1.4px solid currentColor; border-radius: 2px; color: #b7e5d1; }
.folder-icon::before { content: ''; position: absolute; left: -1px; top: -4px; width: 7px; height: 4px; border: 1.4px solid currentColor; border-bottom: 0; border-radius: 2px 2px 0 0; }
.brand img { flex: none; }
.brand small { margin-left: 3px; color: var(--as-accent-soft); font: 600 11px var(--as-mono); }
.nav-links, .tools { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; }
.tools { margin-left: auto; }
.nav-link { position: relative; padding: 12px 10px; color: var(--as-muted); text-decoration: none; font-size: 13px; }
.nav-link:hover, .nav-link.router-link-active { color: var(--as-text); }
.nav-link.router-link-active::after { content: ''; position: absolute; bottom: 4px; left: 10px; right: 10px; height: 2px; background: var(--as-accent-soft); }
.sample-picker, summary { padding: 6px 9px; font-size: 13px; color: var(--as-text-sec); background: var(--as-sub-bg); border: 1px solid var(--as-border-strong); border-radius: 5px; cursor: pointer; }
.settings { position: relative; }
.settings-menu { position: absolute; right: 0; top: calc(100% + 6px); display: grid; gap: 4px; min-width: 140px; padding: 6px; background: var(--as-card-bg); border: 1px solid var(--as-border-strong); border-radius: 6px; }
.main-content { padding: clamp(10px, 1.5vw, 24px) clamp(12px, 2vw, 28px) 24px; }
.open-error { color: #ffb7a9; }
@media (max-width: 650px) { .top-nav { gap: 4px 10px; } .tools { margin-left: 0; } }
</style>
