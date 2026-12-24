<script setup lang="ts">
import { runtime } from '../utils/runtime'
import { ref } from 'vue'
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
</script>

<template>
  <div class="workbench-shell">
    <p v-if="runtime?.cloud" class="cloud-notice" role="note">
      当前为共享演示环境，上传的文件和记录对访客可见，请使用公开样本。
    </p>

    <ScopePanel v-if="!runtime?.cloud" />

    <div v-if="store.errorMessage" class="error-banner">
      {{ store.errorMessage }}
    </div>

    <div class="workbench-grid" :class="{ 'source-collapsed': !sourceOpen }">
      <aside v-if="sourceOpen" class="col-left">
        <div class="col-left-head">
          <span class="col-left-title">数据源</span>
          <button
            type="button"
            class="source-toggle"
            :aria-expanded="sourceOpen"
            @click="sourceOpen = false"
          >
            收起
          </button>
        </div>
        <CsvUploader />
        <CloudLibrary v-if="runtime" />
        <ColumnMapper />
      </aside>

      <div class="col-center">
        <button
          v-if="!sourceOpen"
          type="button"
          class="source-reopen btn-secondary"
          :aria-expanded="sourceOpen"
          @click="sourceOpen = true"
        >
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <polyline points="9 18 15 12 9 6" />
          </svg>
          展开数据源
        </button>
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

    <section class="workbench-diagnosis" aria-label="AI 辅助诊断">
      <DiagnosisPanel />
    </section>
  </div>
</template>

<style scoped>
.workbench-shell {
  display: flex;
  flex-direction: column;
  max-width: 1520px;
  margin: 0 auto;
}
.cloud-notice {
  margin: 0 0 12px;
  padding: 0.5rem 0.85rem;
  font-size: 0.8rem;
  color: var(--as-warn-text);
  background: var(--as-warn-bg);
  border: 1px solid var(--as-warn-border);
  border-radius: var(--as-radius-sm);
}
.error-banner {
  margin-bottom: 12px;
  padding: 0.55rem 0.8rem;
  font-size: 0.84rem;
}
.workbench-grid {
  display: grid;
  grid-template-columns: 260px minmax(0, 1fr) 300px;
  gap: 16px;
  align-items: start;
}
.workbench-grid.source-collapsed {
  grid-template-columns: minmax(0, 1fr) 300px;
}
.col-left,
.col-right {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
}
.col-left-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 2px;
}
.col-left-title {
  font-size: 11px;
  letter-spacing: 0.08em;
  color: var(--as-muted);
}
.source-toggle {
  border: 0;
  padding: 2px 4px;
  background: transparent;
  color: var(--as-muted);
  font-size: 11px;
  cursor: pointer;
  border-radius: 5px;
  transition: color 0.15s ease;
}
.source-toggle:hover {
  color: var(--as-text);
}
.col-center {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}
.source-reopen {
  align-self: flex-start;
  padding: 0.3rem 0.7rem;
  font-size: 12px;
}
.workbench-diagnosis {
  width: 100%;
  min-width: 0;
  margin-top: 16px;
}
@media (max-width: 1120px) {
  .workbench-grid,
  .workbench-grid.source-collapsed {
    grid-template-columns: 240px minmax(0, 1fr);
  }
  .col-right {
    grid-column: 1 / -1;
  }
}
@media (max-width: 760px) {
  .workbench-grid,
  .workbench-grid.source-collapsed {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
