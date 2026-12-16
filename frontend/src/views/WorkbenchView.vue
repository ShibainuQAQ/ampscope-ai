<script setup lang="ts">
import { runtime } from "../utils/runtime"
import { onBeforeUnmount, ref } from 'vue'
import ScopePanel from '../components/ScopePanel.vue'
import CloudLibrary from '../components/CloudLibrary.vue'
import ColumnMapper from '../components/ColumnMapper.vue'
import CsvUploader from '../components/CsvUploader.vue'
import DiagnosisPanel from '../components/DiagnosisPanel.vue'
import MetricsPanel from '../components/MetricsPanel.vue'
import OscilloscopeChart from '../components/OscilloscopeChart.vue'
import { useSessionStore } from '../stores/session'
import { uiTheme } from '../utils/theme'

const store = useSessionStore()
const sourceOpen = ref(true)
const collapsing = ref(false)
let collapseTimer = 0

function setLayoutBusy(busy: boolean) {
  document.documentElement.classList.toggle('is-layout-busy', busy)
}

function toggleSource() {
  if (collapsing.value) return
  collapsing.value = true
  setLayoutBusy(true)
  sourceOpen.value = !sourceOpen.value
  window.clearTimeout(collapseTimer)
  collapseTimer = window.setTimeout(() => {
    collapsing.value = false
    setLayoutBusy(false)
  }, 320)
}

onBeforeUnmount(() => {
  window.clearTimeout(collapseTimer)
  setLayoutBusy(false)
})
</script>

<template>
  <div class="workbench-shell">
    <header class="workbench-intro">
      <p class="kicker">Lab Workbench · 示波器诊断</p>
      <h1>先测量，再推理。</h1>
      <p class="lede">{{ runtime?.cloud ? '共享演示 · 所有访客都能查看文件和诊断历史，请仅使用公开样本。' : '框选信号，查看实测指标，再由模型给出故障假设。' }}</p>
    </header>
    <ScopePanel v-if="!runtime?.cloud" />

    <div v-if="store.errorMessage" class="error-banner">
      {{ store.errorMessage }}
    </div>

    <div
      class="workbench-grid"
      :class="{ 'source-collapsed': !sourceOpen, 'is-collapsing': collapsing }"
    >
      <aside class="col-left">
        <button
          class="source-toggle btn-secondary"
          :aria-expanded="sourceOpen"
          aria-controls="source-controls"
          @click="toggleSource"
        >
          <span class="toggle-dot" :class="{ open: sourceOpen }" aria-hidden="true" />
          {{ sourceOpen ? '收起数据源' : '展开数据源' }}
        </button>
        <Transition name="collapse">
          <div v-show="sourceOpen" id="source-controls" class="source-controls">
            <CsvUploader />
            <CloudLibrary v-if="runtime" />
            <ColumnMapper />
          </div>
        </Transition>
      </aside>

      <div class="col-center">
        <OscilloscopeChart
          :waveform="store.waveform"
          :selection="store.selection"
          :metrics-loading="store.metricsLoading"
          :selection-error="store.selectionError"
          :waveform-loading="store.waveformLoading"
          :theme="uiTheme"
          @select-range="store.updateSelection($event)"
        />
      </div>

      <aside class="col-right">
        <MetricsPanel
          :metrics="store.metrics"
          :selection="store.selection"
          :loading="store.metricsLoading"
        />
      </aside>
    </div>

    <section class="workbench-diagnosis" aria-label="AI 故障归因">
      <DiagnosisPanel />
    </section>
  </div>
</template>

<style scoped>
.workbench-shell {
  display: flex;
  flex-direction: column;
}
.workbench-intro {
  padding: 28px 0 24px;
  border-bottom: 1px solid var(--as-border-strong);
}
.kicker {
  margin: 0 0 10px;
  font-family: var(--as-mono);
  font-size: 10px;
  letter-spacing: 0.16em;
  color: var(--as-muted);
}
.workbench-intro h1 {
  margin: 0 0 10px;
  font-family: var(--as-serif);
  font-weight: 500;
  font-size: 30px;
  line-height: 1.15;
  letter-spacing: -0.02em;
  color: var(--as-text);
}
.lede {
  margin: 0;
  max-width: 64ch;
  font-size: 13px;
  line-height: 1.65;
  color: var(--as-text-sec);
}
.error-banner {
  background: rgba(96, 42, 32, 0.28);
  color: #e8c2ae;
  border: 1px solid rgba(208, 139, 91, 0.4);
  padding: 0.6rem 0.9rem;
  border-radius: 2px;
  font-size: 0.88rem;
}
.workbench-grid {
  display: grid;
  grid-template-columns: minmax(210px, 240px) minmax(0, 1fr) minmax(290px, 330px);
  gap: 0;
  align-items: start;
}
.workbench-grid.source-collapsed {
  grid-template-columns: 120px minmax(0, 1fr) minmax(290px, 330px);
}
.col-left {
  padding-right: 22px;
  border-right: 1px solid var(--as-border);
}
.col-center {
  padding: 0 24px;
  border-right: 1px solid var(--as-border);
}
.col-right {
  padding-left: 22px;
}
.col-left,
.source-controls,
.col-right {
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.col-left .source-toggle {
  align-self: flex-start;
  margin: 10px 0 4px;
  padding: 4px 0;
  border: 0;
  background: transparent;
  color: var(--as-muted);
  font-family: var(--as-mono);
  font-size: 10px;
  letter-spacing: 0.1em;
}
.col-left .source-toggle:hover {
  color: var(--as-text);
  border: 0;
  text-decoration: underline;
  text-underline-offset: 3px;
}
.toggle-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--as-muted);
  transition: background-color 0.15s ease;
}
.toggle-dot.open {
  background: var(--as-accent);
}
.collapse-enter-active,
.collapse-leave-active {
  transition: opacity 0.18s ease, transform 0.2s var(--as-ease-out);
}
.collapse-enter-from,
.collapse-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
.col-center {
  min-width: 0;
}
.workbench-diagnosis {
  width: 100%;
  min-width: 0;
  margin-top: 20px;
}
@media (max-width: 1120px) {
  .workbench-grid,
  .workbench-grid.source-collapsed {
    grid-template-columns: minmax(180px, 230px) minmax(0, 1fr);
  }
  .col-center {
    border-right: 0;
    padding-right: 0;
  }
  .col-right {
    grid-column: 2;
    padding-left: 24px;
    border-top: 1px solid var(--as-border);
  }
}
@media (max-width: 690px) {
  .workbench-grid,
  .workbench-grid.source-collapsed {
    grid-template-columns: minmax(0, 1fr);
  }
  .col-left {
    border-right: 0;
    padding-right: 0;
  }
  .col-center {
    grid-row: 1;
    padding: 0;
    border-top: 1px solid var(--as-border);
  }
  .col-right {
    grid-column: 1;
    padding-left: 0;
  }
}
</style>

