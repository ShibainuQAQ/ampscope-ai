<script setup lang="ts">
import ColumnMapper from '../components/ColumnMapper.vue'
import CsvUploader from '../components/CsvUploader.vue'
import DiagnosisPanel from '../components/DiagnosisPanel.vue'
import MetricsPanel from '../components/MetricsPanel.vue'
import OscilloscopeChart from '../components/OscilloscopeChart.vue'
import { useSessionStore } from '../stores/session'
import { uiTheme } from '../utils/theme'

const store = useSessionStore()
</script>

<template>
  <div class="workbench-shell">
    <div v-if="store.errorMessage" class="error-banner">
      {{ store.errorMessage }}
    </div>

    <div class="workbench-grid">
      <aside class="col-left">
        <CsvUploader />
        <ColumnMapper />
      </aside>

      <main class="col-center">
        <OscilloscopeChart
          :waveform="store.waveform"
          :selection="store.selection"
          :metrics-loading="store.metricsLoading"
          :selection-error="store.selectionError"
          :theme="uiTheme"
          @select-range="store.updateSelection($event)"
        />
      </main>

      <aside class="col-right">
        <MetricsPanel :metrics="store.metrics" :selection="store.selection" />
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
  grid-template-columns: 300px 1fr 360px;
  gap: 1rem;
  align-items: start;
}
.col-left,
.col-right {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}
@media (max-width: 1200px) {
  .workbench-grid {
    grid-template-columns: 1fr;
  }
}
</style>
