<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, RouterView } from 'vue-router'
import FrostOverlay from './components/FrostOverlay.vue'
import MascotStage from './components/MascotStage.vue'
import {
  cycleFrostMode,
  frostMode,
  mascotsEnabled,
  toggleMascots,
  toggleUiTheme,
  uiTheme,
} from './utils/theme'

const themeLabel = computed(() =>
  uiTheme.value === 'claude' ? '✻ 风格：Claude' : '🌊 风格：深海蓝',
)

const mascotLabel = computed(() =>
  mascotsEnabled.value ? '🐾 桌宠：开启' : '🐾 桌宠：关闭',
)

const frostLabel = computed(() => {
  if (frostMode.value === 'full') return '❄ 结霜：全界面'
  if (frostMode.value === 'frame') return '❄ 结霜：仅外框'
  return '❄ 结霜：关闭'
})
</script>

<template>
  <div class="app-container">
    <FrostOverlay :mode="frostMode" :theme="uiTheme" />
    <MascotStage :enabled="mascotsEnabled" />
    <header class="top-nav">
      <div class="brand">
        <span class="brand-title">
          <span v-if="uiTheme === 'claude'" class="brand-spark" aria-hidden="true">✻</span>
          AmpScope AI
        </span>
        <span class="brand-sub">放大电路波形交互式诊断工作台</span>
      </div>
      <nav class="nav-links">
        <RouterLink to="/" class="nav-link">诊断工作台</RouterLink>
        <RouterLink to="/history" class="nav-link">历史回溯</RouterLink>
        <button
          type="button"
          class="nav-pill-btn"
          :class="{ active: uiTheme === 'claude' }"
          title="切换界面风格（Claude 暖曜 / 深海蓝）"
          @click="toggleUiTheme"
        >
          {{ themeLabel }}
        </button>
        <button
          type="button"
          class="nav-pill-btn"
          :class="{ active: mascotsEnabled }"
          title="开启或关闭底部像素桌面宠物"
          @click="toggleMascots"
        >
          {{ mascotLabel }}
        </button>
        <button
          type="button"
          class="nav-pill-btn"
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
  color: var(--as-text);
  padding-bottom: 56px;
}
.top-nav {
  position: sticky;
  top: 0;
  z-index: 50;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.85rem 1.5rem;
  background: var(--as-nav-bg);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--as-border);
}
.brand {
  display: flex;
  align-items: baseline;
  gap: 0.75rem;
}
.brand-title {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 1.2rem;
  font-weight: 700;
  color: var(--as-accent-soft);
}
.brand-spark {
  color: var(--as-accent);
  font-size: 1.05rem;
}
.brand-sub {
  font-size: 0.85rem;
  color: var(--as-muted);
}
.nav-links {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.55rem;
}
.nav-link {
  color: var(--as-text-sec);
  text-decoration: none;
  padding: 0.35rem 0.75rem;
  border-radius: 6px;
  font-size: 0.9rem;
}
.nav-link.router-link-active {
  background: var(--as-sub-bg);
  color: var(--as-accent-soft);
  border: 1px solid var(--as-border);
}
.nav-pill-btn {
  border-radius: 999px;
  padding: 0.32rem 0.78rem;
  font-size: 0.78rem;
  color: var(--as-text-sec);
  background: rgba(34, 32, 29, 0.72);
  border: 1px solid var(--as-border);
  cursor: pointer;
  transition: background-color 0.15s, border-color 0.15s, color 0.15s, box-shadow 0.15s;
}
.nav-pill-btn:hover {
  background: var(--as-sub-bg);
  color: var(--as-text);
}
.nav-pill-btn.active {
  color: var(--as-text);
  background: color-mix(in srgb, var(--as-accent) 22%, transparent);
  border-color: color-mix(in srgb, var(--as-accent-soft) 48%, transparent);
  box-shadow: 0 0 12px -3px color-mix(in srgb, var(--as-accent) 45%, transparent);
}
.main-content {
  padding: 1.25rem 1.5rem;
}
</style>
