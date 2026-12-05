<script setup lang="ts">
import type { MetricsResult, SelectionRange } from '../api/client'

defineProps<{
  metrics: MetricsResult | null
  selection: SelectionRange | null
}>()
</script>

<template>
  <section class="panel-card">
    <h2 class="panel-title">实测物理指标 (FFT / THD)</h2>
    <p v-if="selection?.t_start != null && selection?.t_end != null" class="selection-tag">
      选区窗口：[{{ selection.t_start.toExponential(3) }} s, {{ selection.t_end.toExponential(3) }} s]
    </p>
    <div v-if="!metrics" class="muted-tip">暂无实测指标数据。</div>
    <div v-else class="metrics-body">
      <div class="metric-grid">
        <div class="metric-item">
          <span class="label">基频</span>
          <strong>{{ metrics.freq_fundamental == null ? '不可用' : `${metrics.freq_fundamental.toFixed(2)} Hz` }}</strong>
        </div>
        <div class="metric-item">
          <span class="label">峰峰值 Vpp</span>
          <strong>{{ metrics.vpp.toFixed(4) }} V</strong>
        </div>
        <div class="metric-item">
          <span class="label">有效值 Vrms</span>
          <strong>{{ metrics.vrms.toFixed(4) }} V</strong>
        </div>
        <div class="metric-item">
          <span class="label">THD</span>
          <strong>{{ metrics.thd_percent == null ? '不可用' : `${metrics.thd_percent.toFixed(3)} %` }}</strong>
        </div>
        <div v-if="metrics.gain_db !== null" class="metric-item">
          <span class="label">通道增益 (CH1/CH2)</span>
          <strong>{{ metrics.gain_db.toFixed(2) }} dB</strong>
        </div>
        <div class="metric-item">
          <span class="label">样本数</span>
          <strong>{{ metrics.sample_count }}</strong>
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
.selection-tag {
  font-size: 0.78rem;
  color: #38bdf8;
  margin: 0 0 0.6rem;
}
.metric-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.55rem;
}
.metric-item {
  background: #0f172a;
  border: 1px solid #1e293b;
  border-radius: 6px;
  padding: 0.5rem;
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}
.metric-item .label {
  font-size: 0.75rem;
  color: #94a3b8;
}
.harmonics-box {
  margin-top: 0.75rem;
}
.harmonics-box h3 {
  font-size: 0.85rem;
  margin: 0 0 0.4rem;
  color: #cbd5e1;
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
  color: #e2e8f0;
}
</style>
