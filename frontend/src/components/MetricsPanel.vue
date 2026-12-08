<script setup lang="ts">
import { computed } from 'vue'
import { formatThd, type MetricsResult, type SelectionRange } from '../api/client'
import AnimatedNumber from './AnimatedNumber.vue'

const props = defineProps<{
  metrics: MetricsResult | null
  selection: SelectionRange | null
  loading?: boolean
}>()

/** Re-key the grid whenever measured values change so the reveal re-runs. */
const metricsKey = computed<string>(() => {
  if (!props.metrics) return 'empty'
  const start = props.selection?.t_start ?? 'all'
  const end = props.selection?.t_end ?? 'all'
  return `${start}-${end}-${props.metrics.sample_count}-${props.metrics.vpp}`
})
</script>

<template>
  <section class="panel-card metrics-panel">
    <h2 class="panel-title"><span class="panel-index">05</span>实测指标<span class="panel-note">FFT / THD</span></h2>

    <p v-if="selection?.t_start != null && selection?.t_end != null" class="selection-tag">
      选区窗口：[{{ selection.t_start.toExponential(3) }} s, {{ selection.t_end.toExponential(3) }} s]
    </p>

    <div v-if="loading" class="metric-grid skeleton-grid" aria-busy="true" aria-label="指标计算中">
      <div v-for="n in 6" :key="n" class="metric-item skeleton-card">
        <span class="skeleton skeleton-line" style="width: 42%" />
        <span class="skeleton skeleton-line" style="width: 68%; height: 14px" />
      </div>
    </div>

    <div v-else-if="!metrics" class="metrics-empty">
      <p class="muted-tip">暂无实测指标数据。</p>
      <p class="muted-tip faint">完成列映射后自动计算基频、Vpp、Vrms、THD 与增益。</p>
    </div>

    <div v-else :key="metricsKey" class="metrics-body" aria-live="polite">
      <div class="metric-grid">
        <div class="metric-item" style="--i: 0">
          <span class="label">基频</span>
          <strong>
            <AnimatedNumber :value="metrics.freq_fundamental" :digits="2" suffix=" Hz" />
          </strong>
        </div>
        <div class="metric-item" style="--i: 1">
          <span class="label">峰峰值 Vpp</span>
          <strong><AnimatedNumber :value="metrics.vpp" :digits="4" suffix=" V" /></strong>
        </div>
        <div class="metric-item" style="--i: 2">
          <span class="label">有效值 Vrms</span>
          <strong><AnimatedNumber :value="metrics.vrms" :digits="4" suffix=" V" /></strong>
        </div>
        <div class="metric-item" style="--i: 3">
          <span class="label">THD</span>
          <strong>{{ formatThd(metrics) }}</strong>
        </div>
        <div v-if="metrics.gain_db !== null" class="metric-item" style="--i: 4">
          <span class="label">通道增益 (CH1/CH2)</span>
          <strong><AnimatedNumber :value="metrics.gain_db" :digits="2" suffix=" dB" /></strong>
        </div>
        <div class="metric-item" style="--i: 5">
          <span class="label">样本数</span>
          <strong><AnimatedNumber :value="metrics.sample_count" :digits="0" /></strong>
        </div>
      </div>

      <div v-if="metrics.harmonics.length > 0" class="harmonics-box">
        <h3>谐波分量</h3>
        <ul>
          <li v-for="(h, index) in metrics.harmonics" :key="h.order" :style="{ '--i': index }">
            <span>{{ h.order }} 次 ({{ h.frequency_hz.toFixed(1) }} Hz)</span>
            <span>{{ h.amplitude_v.toFixed(4) }} V</span>
          </li>
        </ul>
      </div>
    </div>
  </section>
</template>

<style scoped>
.metrics-panel {
  position: relative;
}
.selection-tag {
  font-size: 0.78rem;
  color: var(--as-accent-soft);
  margin: 0 0 0.6rem;
  animation: fade-in-soft 0.2s ease both;
}
.metric-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 0.9rem;
}
.metric-item {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  padding: 0.55rem 0.1rem;
  border-bottom: 1px solid var(--as-border);
}
.metric-item .label {
  font-size: 0.75rem;
  color: var(--as-muted);
}
.metric-item strong {
  color: var(--as-text);
  font-weight: 500;
}
.metrics-body .metric-item {
  animation: rise-in 0.3s var(--as-ease-out) both;
  animation-delay: calc(var(--i, 0) * 35ms);
}
.skeleton-grid {
  gap: 0.55rem;
}
.skeleton-grid .metric-item {
  gap: 0.45rem;
  padding: 0.5rem;
  border: 1px solid var(--as-border);
  border-radius: 8px;
}
.harmonics-box {
  margin-top: 0.75rem;
}
.harmonics-box h3 {
  font-size: 0.85rem;
  margin: 0 0 0.4rem;
  color: var(--as-text-sec);
}
.harmonics-box ul {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  font-size: 0.8rem;
}
.harmonics-box li {
  display: flex;
  justify-content: space-between;
  color: var(--as-text-sec);
  padding: 0.18rem 0.3rem;
  border-radius: 5px;
  transition: background-color 0.15s ease;
  animation: fade-in-soft 0.2s ease both;
  animation-delay: calc(0.1s + var(--i, 0) * 25ms);
}
.harmonics-box li:hover {
  background: var(--as-sub-bg);
}
.metrics-empty {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.25rem;
  padding: 0.4rem 0;
  text-align: left;
}
.metrics-empty .faint {
  font-size: 0.75rem;
  opacity: 0.7;
}
</style>
