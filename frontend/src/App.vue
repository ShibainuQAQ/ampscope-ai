<script setup lang="ts">
import { runtime } from "./utils/runtime"
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import FrostOverlay from './components/FrostOverlay.vue'
import BackgroundSnow from './components/BackgroundSnow.vue'
import AmbientColor from './components/AmbientColor.vue'
import AiSettings from './components/AiSettings.vue'
import MascotStage from './components/MascotStage.vue'
import { useSessionStore } from './stores/session'
import {
  THEME_LABELS,
  cycleFrostMode,
  frostMode,
  mascotsEnabled,
  toggleMascots,
  toggleUiTheme,
  uiTheme,
} from './utils/theme'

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
const entering = ref(true)
let entryTimer = 0

onMounted(() => {
  entryTimer = window.setTimeout(() => {
    entering.value = false
  }, 1330)
})

onBeforeUnmount(() => {
  window.clearTimeout(entryTimer)
})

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
    <AmbientColor :theme="uiTheme" />
    <BackgroundSnow v-if="uiTheme === 'parchment' && frostMode !== 'off'" />
    <FrostOverlay v-if="frostMode !== 'off'" :mode="frostMode" :theme="uiTheme" />
    <MascotStage v-if="mascotsEnabled" :enabled="mascotsEnabled" />
    <header class="top-nav">
      <RouterLink
        to="/"
        class="brand icon-control"
        :class="{ editorial: uiTheme === 'claude' || uiTheme === 'parchment' }"
      >
        <img
          class="brand-logo motion-icon"
          src="/ampscope-logo.png"
          alt=""
          width="36"
          height="36"
        />
        <span class="brand-name">AmpScope</span>
        <small>AI</small>
      </RouterLink>
      <nav class="nav-links" aria-label="工作区">
        <RouterLink to="/" class="nav-link">工作台</RouterLink>
        <RouterLink to="/history" class="nav-link">诊断历史</RouterLink>
      </nav>
      <div class="tools">
        <input ref="picker" type="file" accept=".csv,text/csv" hidden @change="onPick" />
        <button
          class="btn-primary icon-control"
          :disabled="store.uploading || sampleLoading"
          @click="picker?.click()"
        >
          <span class="motion-icon folder-icon" aria-hidden="true" />{{ runtime?.cloud ? '上传共享 CSV' : '打开 CSV' }}
        </button>
        <select
          class="sample-picker"
          aria-label="载入样本"
          :disabled="store.uploading || sampleLoading"
          @change="loadSample"
        >
          <option value="">{{ sampleLoading ? '正在载入…' : '内置样本' }}</option>
          <option v-for="sample in samples" :key="sample.file" :value="sample.file">
            {{ sample.label }}
          </option>
        </select>
        <button
          type="button"
          class="theme-chip"
          title="切换主题配色（Claude 暖炭 / Claude 羊皮纸 / 石墨 / 深蓝）"
          @click="toggleUiTheme"
        >
          主题 · {{ THEME_LABELS[uiTheme] }}
        </button>
        <AiSettings />
        <details class="settings">
          <summary>外观</summary>
          <div class="settings-menu">
            <button type="button" class="btn-secondary" @click="toggleUiTheme">
              配色 · {{ THEME_LABELS[uiTheme] }}
            </button>
            <button type="button" class="btn-secondary" @click="toggleMascots">
              桌宠 · {{ mascotsEnabled ? '开启' : '关闭' }}
            </button>
            <button type="button" class="btn-secondary" @click="cycleFrostMode">
              结霜 · {{ { full: '全界面', frame: '外框', off: '关闭' }[frostMode] }}
            </button>
          </div>
        </details>
      </div>
    </header>
    <main class="main-content">
      <p v-if="openError" class="open-error" role="alert">{{ openError }}</p>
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
  padding-bottom: 52px;
}
.top-nav {
  position: sticky;
  top: 0;
  z-index: 50;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px 24px;
  min-height: 62px;
  padding: 6px clamp(12px, 2vw, 28px);
  background: var(--as-nav-bg, var(--as-input-bg));
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border-bottom: 1px solid var(--as-border);
  animation: nav-drop 0.32s var(--as-ease-out) both;
}
@keyframes nav-drop {
  from { opacity: 0; transform: translateY(-4px); }
  to { opacity: 1; transform: translateY(0); }
}
.brand {
  display: flex;
  align-items: center;
  gap: 7px;
  color: var(--as-text);
  font-size: 18px;
  font-weight: 600;
  letter-spacing: -0.02em;
  text-decoration: none;
  white-space: nowrap;
}
.brand.editorial .brand-name {
  font-family: var(--as-serif);
  font-weight: 500;
  font-size: 19px;
  letter-spacing: -0.02em;
}
.icon-control.btn-primary {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.folder-icon {
  position: relative;
  width: 14px;
  height: 10px;
  margin-top: 3px;
  border: 1.4px solid currentColor;
  border-radius: 2px;
  color: rgba(255, 255, 255, 0.9);
}
.folder-icon::before {
  content: '';
  position: absolute;
  left: -1px;
  top: -4px;
  width: 7px;
  height: 4px;
  border: 1.4px solid currentColor;
  border-bottom: 0;
  border-radius: 2px 2px 0 0;
}
.brand-logo {
  flex: none;
  border-radius: 7px;
  background: #1b2023;
}
.brand small {
  margin-left: 1px;
  padding: 1px 5px;
  border-radius: 4px;
  color: var(--as-muted);
  background: var(--as-sub-bg);
  border: 1px solid var(--as-border);
  font: 500 10px var(--as-mono);
  letter-spacing: 0.04em;
}
.nav-links,
.tools {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
}
.tools {
  margin-left: auto;
}
.nav-link {
  position: relative;
  padding: 12px 10px;
  color: var(--as-muted);
  text-decoration: none;
  font-size: 13px;
  border-radius: 8px;
  transition: color 0.2s ease, background-color 0.2s ease;
}
.nav-link:hover,
.nav-link.router-link-active {
  color: var(--as-text);
}
.nav-link::after {
  content: '';
  position: absolute;
  bottom: 4px;
  left: 10px;
  right: 10px;
  height: 2px;
  border-radius: 2px;
  background: linear-gradient(90deg, var(--as-accent-soft), var(--as-accent));
  transform: scaleX(0);
  transform-origin: left;
  transition: transform 0.3s var(--as-ease-out);
}
.nav-link:hover::after {
  transform: scaleX(0.55);
}
.nav-link.router-link-active::after {
  transform: scaleX(1);
}
.sample-picker,
.theme-chip,
summary {
  padding: 6px 10px;
  font-family: var(--as-sans);
  font-size: 13px;
  color: var(--as-text-sec);
  background: var(--as-sub-bg);
  border: 1px solid var(--as-border-strong);
  border-radius: 7px;
  cursor: pointer;
}
.theme-chip:hover,
summary:hover {
  color: var(--as-text);
  border-color: var(--as-muted);
}
.settings {
  position: relative;
  z-index: 60;
}
.settings-menu {
  position: absolute;
  right: 0;
  top: calc(100% + 6px);
  z-index: 65;
  display: grid;
  gap: 5px;
  min-width: 162px;
  padding: 7px;
  background: var(--as-card-bg);
  border: 1px solid var(--as-border-strong);
  border-radius: 10px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.22);
  transform-origin: top right;
}
details[open] > .settings-menu {
  animation: menu-pop 0.18s var(--as-ease-out) both;
}
@keyframes menu-pop {
  from { opacity: 0; transform: translateY(-3px); }
  to { opacity: 1; transform: translateY(0); }
}
.main-content {
  position: relative;
  padding: clamp(10px, 1.5vw, 24px) clamp(12px, 2vw, 28px) 24px;
}
.open-error {
  color: #ffb7a9;
}
@media (max-width: 650px) {
  .top-nav {
    gap: 4px 10px;
  }
  .tools {
    margin-left: 0;
  }
}
</style>
