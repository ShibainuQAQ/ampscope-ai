<script setup lang="ts">
import { computed } from 'vue'
import { formatThd, type MetricsResult, type SelectionRange } from '../api/client'
import AnimatedNumber from './AnimatedNumber.vue'

const props = defineProps<{
  metrics: MetricsResult | null
  selection: SelectionRange | null
  loading?: boolean
}>()

const thd = computed(() => {
  if (props.metrics?.thd_percent == null) return { value: '—', orders: '' }
  const [value, orders] = formatThd(props.metrics).split('（')
  return { value, orders: orders?.replace('）', '') }
})
</script>

<template>
  <section class="panel-card metrics-panel">
    <div class="metrics-head">
      <h2 class="panel-title">实测指标</h2>
      <span v-if="metrics" class="ch-tag"><i class="ch-swatch ch-swatch--ch1" aria-hidden="true" />CH1</span>
    </div>

    <p v-if="selection?.t_start != null && selection?.t_end != null" class="selection-tag">
      选区窗口：[{{ selection.t_start.toExponential(3) }} s, {{ selection.t_end.toExponential(3) }} s]
    </p>

    <div v-if="loading" aria-busy="true" aria-label="指标计算中">
      <div class="hero-metrics">
        <div v-for="n in 2" :key="n" class="skeleton" />
      </div>
      <div v-for="n in 4" :key="n" class="skeleton skeleton-line" />
    </div>

    <div v-else-if="!metrics" class="metrics-empty">
      <p class="muted-tip">载入波形后，这里会自动算出基频、峰峰值、有效值、THD 和增益。</p>
    </div>

    <div v-else class="metrics-body" aria-live="polite">
      <div class="hero-metrics">
        <div>
          <span class="label">峰峰值 Vpp</span>
          <strong><AnimatedNumber :value="metrics.vpp" :digits="4" suffix=" V" /></strong>
        </div>
        <div>
          <span class="label">THD<small v-if="thd.orders"> · {{ thd.orders }}</small></span>
          <strong>{{ thd.value }}</strong>
        </div>
      </div>
      <div class="metric-list">
        <div>
          <span class="label">基频</span>
          <strong>
            <AnimatedNumber :value="metrics.freq_fundamental" :digits="2" suffix=" Hz" />
          </strong>
        </div>
        <div>
          <span class="label">有效值 Vrms</span>
          <strong><AnimatedNumber :value="metrics.vrms" :digits="4" suffix=" V" /></strong>
        </div>
        <div v-if="metrics.gain_db !== null">
          <span class="label">通道增益 (CH1/CH2)</span>
          <strong><AnimatedNumber :value="metrics.gain_db" :digits="2" suffix=" dB" /></strong>
        </div>
        <div>
          <span class="label">样本数</span>
          <strong><AnimatedNumber :value="metrics.sample_count" :digits="0" /></strong>
        </div>
      </div>

      <div v-if="metrics.harmonics.length > 0" class="harmonics-box">
        <h3>谐波分量</h3>
        <ul>
          <li v-for="h in metrics.harmonics" :key="h.order">
            <span>{{ h.order }} 次 ({{ h.frequency_hz.toFixed(1) }} Hz)</span>
            <span>{{ h.amplitude_v.toFixed(4) }} V</span>
          </li>
        </ul>
      </div>
    </div>
  </section>
</template>

<style scoped>
.metrics-head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}
.panel-title { margin: 0; }
.selection-tag {
  display: inline-block;
  margin: 0 0 12px;
  padding: 3px 8px;
  background: var(--as-sub-bg);
  color: var(--as-accent);
  border-radius: var(--as-radius-sm);
  font-size: 12px;
  overflow-wrap: anywhere;
}
.hero-metrics {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--as-border);
}
.label { color: var(--as-muted); font-size: 13px; }
strong { font-size: 14px; font-weight: 500; overflow-wrap: anywhere; }
.hero-metrics strong { display: block; margin-top: 4px; font-size: 22px; }
.metric-list > div,
.harmonics-box li {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
  padding: 8px 0;
  border-bottom: 1px solid var(--as-border);
}
.metric-list > div:last-child,
.harmonics-box li:last-child { border-bottom: none; }
.metric-list strong,
.harmonics-box li span:last-child { text-align: right; }
.harmonics-box h3 { margin: 12px 0 4px; font-size: 13px; font-weight: 500; }
.harmonics-box ul { margin: 0; padding: 0; list-style: none; }
.harmonics-box li { font-size: 12px; padding: 5px 0; }
.hero-metrics .skeleton { height: 52px; }
.skeleton-line { margin: 18px 0; }
.hero-metrics strong, .metric-list strong, .selection-tag, .harmonics-box li, small {
  font-family: var(--as-mono);
  font-variant-numeric: tabular-nums;
}
</style>
