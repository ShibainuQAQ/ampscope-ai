<script setup lang="ts">
import { ref } from 'vue'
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
    <div v-if="store.errorMessage" class="error-banner">
      {{ store.errorMessage }}
    </div>

    <div class="workbench-grid" :class="{ 'source-collapsed': !sourceOpen }">
      <aside class="col-left">
        <button class="source-toggle btn-secondary" :aria-expanded="sourceOpen" aria-controls="source-controls" @click="sourceOpen = !sourceOpen">
          <span class="toggle-dot" :class="{ open: sourceOpen }" aria-hidden="true" />
          {{ sourceOpen ? '收起数据源' : '展开数据源' }}
        </button>
        <Transition name="collapse">
          <div v-show="sourceOpen" id="source-controls" class="source-controls">
            <CsvUploader />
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
        <DiagnosisPanel />
      </aside>
    </div>
  </div>
</template>

<style scoped>
.workbench-shell {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}
.error-banner {
  background: #7f1d1d;
  color: #fecaca;
  border: 1px solid #ef4444;
  padding: 0.6rem 0.9rem;
  border-radius: 8px;
  font-size: 0.88rem;
}
.workbench-grid {
  display: grid;
  grid-template-columns: minmax(200px, 0.82fr) minmax(0, 2.45fr) minmax(310px, 1fr);
  gap: 10px;
  align-items: start;
}
.workbench-grid.source-collapsed { grid-template-columns: 100px minmax(0, 1fr) minmax(250px, 27%); }
.col-left,
.source-controls,
.col-right {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}
.source-toggle { align-self: start; display: inline-flex; align-items: center; gap: 7px; }
.toggle-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--as-muted);
  transition: background-color 0.18s ease;
}
.toggle-dot.open {
  background: var(--as-accent-soft);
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
.col-center { min-width: 0; }
@media (max-width: 1120px) {
  .workbench-grid { grid-template-columns: minmax(180px, 230px) minmax(0, 1fr); }
  .workbench-grid.source-collapsed { grid-template-columns: 100px minmax(0, 1fr); }
  .col-right { grid-column: 2; }
}
@media (max-width: 690px) {
  .workbench-grid, .workbench-grid.source-collapsed { grid-template-columns: minmax(0, 1fr); }
  .col-center { grid-row: 1; }
  .col-right { grid-column: 1; }
}
</style>
