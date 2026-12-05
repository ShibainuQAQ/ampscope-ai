<script setup lang="ts">
import { computed, ref } from 'vue'
import { RouterLink, RouterView } from 'vue-router'
import FrostOverlay from './components/FrostOverlay.vue'
import type { FrostMode } from './utils/frost'

const FROST_STORAGE_KEY = 'ampscope_frost_mode'
const FROST_CYCLE: FrostMode[] = ['full', 'frame', 'off']

function readInitialFrostMode(): FrostMode {
  try {
    const saved = localStorage.getItem(FROST_STORAGE_KEY)
    if (saved === 'full' || saved === 'frame' || saved === 'off') {
      return saved
    }
  } catch {
    // Ignore storage access errors in restricted environments
  }
  return 'full'
}

const frostMode = ref<FrostMode>(readInitialFrostMode())

const frostLabel = computed(() => {
  if (frostMode.value === 'full') return '❄ 结霜：全界面'
  if (frostMode.value === 'frame') return '❄ 结霜：仅外框'
  return '❄ 结霜：关闭'
})

function cycleFrostMode() {
  const idx = FROST_CYCLE.indexOf(frostMode.value)
  const next = FROST_CYCLE[(idx + 1) % FROST_CYCLE.length] ?? 'full'
  frostMode.value = next
  try {
    localStorage.setItem(FROST_STORAGE_KEY, next)
  } catch {
    // Ignore storage write errors
  }
}
</script>

<template>
  <div class="app-container">
    <FrostOverlay :mode="frostMode" />
    <header class="top-nav">
      <div class="brand">
        <span class="brand-title">AmpScope AI</span>
        <span class="brand-sub">放大电路波形交互式诊断工作台</span>
      </div>
      <nav class="nav-links">
        <RouterLink to="/" class="nav-link">诊断工作台</RouterLink>
        <RouterLink to="/history" class="nav-link">历史回溯</RouterLink>
        <button
          type="button"
          class="frost-toggle-btn"
          :class="{ active: frostMode !== 'off' }"
          title="切换界面冬日结霜特效（全界面 / 仅外框 / 关闭）"
          @click="cycleFrostMode"
        >
          {{ frostLabel }}
        </button>
      </nav>
    </header>
    <main class="main-content">
      <RouterView />
    </main>
  </div>
</template>

<style scoped>
.app-container {
  min-height: 100vh;
  background: transparent;
  color: #f8fafc;
}
.top-nav {
  position: sticky;
  top: 0;
  z-index: 50;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.85rem 1.5rem;
  background: rgba(15, 23, 42, 0.82);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid rgba(148, 163, 184, 0.2);
}
.brand {
  display: flex;
  align-items: baseline;
  gap: 0.75rem;
}
.brand-title {
  font-size: 1.2rem;
  font-weight: 700;
  color: #38bdf8;
}
.brand-sub {
  font-size: 0.85rem;
  color: #94a3b8;
}
.nav-links {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}
.nav-link {
  color: #cbd5e1;
  text-decoration: none;
  padding: 0.35rem 0.75rem;
  border-radius: 6px;
  font-size: 0.9rem;
}
.nav-link.router-link-active {
  background: #1e293b;
  color: #38bdf8;
}
.frost-toggle-btn {
  border-radius: 999px;
  padding: 0.32rem 0.8rem;
  font-size: 0.8rem;
  color: #cbd5e1;
  background: rgba(30, 41, 59, 0.72);
  border: 1px solid rgba(148, 163, 184, 0.25);
  cursor: pointer;
  transition: background-color 0.15s, border-color 0.15s, color 0.15s;
}
.frost-toggle-btn:hover {
  background: rgba(51, 65, 85, 0.85);
  color: #f8fafc;
}
.frost-toggle-btn.active {
  color: #e0f2fe;
  background: rgba(14, 116, 144, 0.28);
  border-color: rgba(125, 211, 252, 0.48);
  box-shadow: 0 0 12px -2px rgba(56, 189, 248, 0.35);
}
.main-content {
  padding: 1.25rem 1.5rem;
}
</style>
