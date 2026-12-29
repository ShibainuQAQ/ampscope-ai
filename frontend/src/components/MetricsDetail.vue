<script setup lang="ts">
import { formatNumber, type SafeMetrics } from '../utils/metrics'
import AnimatedNumber from './AnimatedNumber.vue'

const props = defineProps<{
  metrics: SafeMetrics | null
}>()

const distortionChannels = (): Array<{
  name: string
  evidence: NonNullable<SafeMetrics['distortion']>['ch1']
}> => {
  if (!props.metrics?.distortion) return []
  const channels: Array<{
    name: string
    evidence: NonNullable<SafeMetrics['distortion']>['ch1']
  }> = [{ name: 'CH1', evidence: props.metrics.distortion.ch1 }]
  if (props.metrics.distortion.ch2) {
    channels.push({ name: 'CH2', evidence: props.metrics.distortion.ch2 })
  }
  return channels
}
</script>

<template>
  <section class="metrics-detail">
    <p v-if="!metrics" class="muted-tip">该记录未保存实测物理指标。</p>
    <template v-else>
      <div class="metric-grid">
        <div class="metric-item">
          <span class="label">基频</span>
          <strong><AnimatedNumber :value="metrics.freqFundamental" :digits="2" suffix=" Hz" /></strong>
        </div>
        <div class="metric-item">
          <span class="label">峰峰值 Vpp</span>
          <strong><AnimatedNumber :value="metrics.vpp" :digits="4" suffix=" V" /></strong>
        </div>
        <div class="metric-item">
          <span class="label">有效值 Vrms</span>
          <strong><AnimatedNumber :value="metrics.vrms" :digits="4" suffix=" V" /></strong>
        </div>
        <div class="metric-item">
          <span class="label">THD</span>
          <strong>{{ metrics.thdText }}</strong>
        </div>
        <div class="metric-item">
          <span class="label">通道增益（CH1/CH2）</span>
          <strong><AnimatedNumber :value="metrics.gainDb" :digits="2" suffix=" dB" /></strong>
        </div>
        <div class="metric-item">
          <span class="label">样本数</span>
          <strong><AnimatedNumber :value="metrics.sampleCount" :digits="0" /></strong>
        </div>
      </div>

      <p v-if="metrics.spectrumUnavailableReason" class="reason-tip">
        频谱指标说明：{{ metrics.spectrumUnavailableReason }}
      </p>

      <div class="sub-block">
        <h3>谐波分量</h3>
        <p v-if="metrics.harmonics.length === 0" class="muted-tip">该记录未保存谐波数据。</p>
        <table v-else class="data-table">
          <thead>
            <tr>
              <th>阶次</th>
              <th>频率</th>
              <th>幅值</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="harmonic in metrics.harmonics" :key="harmonic.order">
              <td>{{ harmonic.order }}</td>
              <td>{{ formatNumber(harmonic.frequencyHz, 2, 'Hz') }}</td>
              <td>{{ formatNumber(harmonic.amplitudeV, 4, 'V') }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-if="metrics.distortion" class="sub-block">
        <h3>波形失真证据（时间域）</h3>
        <table class="data-table">
          <thead>
            <tr>
              <th>通道</th>
              <th>正峰值</th>
              <th>负峰值</th>
              <th>半波不对称</th>
              <th>顶部平坦度</th>
              <th>底部平坦度</th>
              <th>过零平坦度</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="channel in distortionChannels()" :key="channel.name">
              <td>
                <span v-if="channel.name === 'CH1'" class="ch-tag"><i class="ch-swatch ch-swatch--ch1" aria-hidden="true" />{{ channel.name }}</span>
                <span v-else-if="channel.name === 'CH2'" class="ch-tag"><i class="ch-swatch ch-swatch--ch2" aria-hidden="true" />{{ channel.name }}</span>
                <template v-else>{{ channel.name }}</template>
              </td>
              <td>{{ formatNumber(channel.evidence?.positivePeakV, 4, 'V') }}</td>
              <td>{{ formatNumber(channel.evidence?.negativePeakV, 4, 'V') }}</td>
              <td>{{ formatNumber(channel.evidence?.halfWaveAsymmetryPercent, 2, '%') }}</td>
              <td>{{ formatNumber(channel.evidence?.upperFlatnessPercent, 2, '%') }}</td>
              <td>{{ formatNumber(channel.evidence?.lowerFlatnessPercent, 2, '%') }}</td>
              <td>
                {{ formatNumber(channel.evidence?.zeroCrossingFlatnessPercent, 2, '%') }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
  </section>
</template>

<style scoped>
.metrics-detail {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}
.metric-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 0.55rem;
}
.metric-item {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  padding: 0.5rem;
  border-radius: 8px;
  background: var(--as-sub-bg);
  border: 1px solid var(--as-border);
  transition: border-color 0.18s ease;
}
.metric-item:hover {
  border-color: var(--as-border-strong);
}
.metric-item .label {
  font-size: 0.75rem;
  color: var(--as-muted);
}
.reason-tip {
  margin: 0;
  font-size: 0.78rem;
  color: var(--as-warn-text);
  background: var(--as-warn-bg);
  border: 1px solid var(--as-warn-border);
  border-radius: var(--as-radius-sm);
  padding: 0.4rem 0.6rem;
}
.sub-block h3 {
  font-size: 0.85rem;
  margin: 0 0 0.4rem;
  color: var(--as-text-sec);
}
.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.78rem;
}
.data-table th,
.data-table td {
  border: 1px solid var(--as-border);
  padding: 0.32rem 0.45rem;
  text-align: left;
  white-space: nowrap;
}
.data-table th {
  background: var(--as-input-bg);
  color: var(--as-text-sec);
  font-weight: 500;
}
.data-table tbody tr {
  transition: background-color 0.2s ease;
}
.data-table tbody tr:hover {
  background: var(--as-sub-bg);
}
.data-table td, .metric-item strong {
  font-family: var(--as-mono);
  font-variant-numeric: tabular-nums;
}
</style>
