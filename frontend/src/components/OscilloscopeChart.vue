<script setup lang="ts">
import * as echarts from 'echarts'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { SelectionRange, WaveformResponse } from '../api/client'

const props = defineProps<{
  waveform: WaveformResponse | null
}>()

const emit = defineEmits<{
  (e: 'select-range', range: SelectionRange | null): void
}>()

const chartContainer = ref<HTMLDivElement | null>(null)
let chartInstance: echarts.ECharts | null = null

interface BrushEndArea {
  coordRange?: [number, number]
}

interface BrushEndEvent {
  areas?: BrushEndArea[]
}

function renderChart() {
  if (!chartInstance) {
    return
  }

  if (!props.waveform) {
    chartInstance.clear()
    return
  }

  const { time, ch1, ch2 } = props.waveform
  const ch1SeriesData = time.map((t, idx) => [t, ch1[idx]])
  const series: echarts.SeriesOption[] = [
    {
      name: 'CH1 (V)',
      type: 'line',
      showSymbol: false,
      sampling: 'lttb',
      lineStyle: { width: 1.6, color: '#38bdf8' },
      data: ch1SeriesData,
    },
  ]

  if (ch2 && ch2.length === time.length) {
    series.push({
      name: 'CH2 (V)',
      type: 'line',
      showSymbol: false,
      sampling: 'lttb',
      lineStyle: { width: 1.6, color: '#facc15' },
      data: time.map((t, idx) => [t, ch2[idx]]),
    })
  }

  chartInstance.setOption(
    {
      backgroundColor: '#0b1120',
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'cross' },
      },
      legend: {
        data: ch2 ? ['CH1 (V)', 'CH2 (V)'] : ['CH1 (V)'],
        textStyle: { color: '#e2e8f0' },
      },
      toolbox: {
        feature: {
          brush: { type: ['lineX', 'clear'] },
          restore: {},
        },
        iconStyle: { borderColor: '#94a3b8' },
      },
      brush: {
        xAxisIndex: 0,
        brushMode: 'single',
        brushType: 'lineX',
      },
      grid: { left: 56, right: 24, top: 44, bottom: 70 },
      xAxis: {
        type: 'value',
        name: 'Time (s)',
        axisLabel: { color: '#94a3b8' },
        splitLine: { lineStyle: { color: '#1e293b' } },
      },
      yAxis: {
        type: 'value',
        name: 'Voltage (V)',
        axisLabel: { color: '#94a3b8' },
        splitLine: { lineStyle: { color: '#1e293b' } },
      },
      dataZoom: [
        { type: 'inside', xAxisIndex: 0 },
        { type: 'slider', xAxisIndex: 0, bottom: 16 },
      ],
      series,
    },
    true,
  )
}

function handleResize() {
  chartInstance?.resize()
}

onMounted(() => {
  if (!chartContainer.value) {
    return
  }
  chartInstance = echarts.init(chartContainer.value)
  chartInstance.on('brushEnd', (rawParams: unknown) => {
    const params = rawParams as BrushEndEvent
    const range = params.areas?.[0]?.coordRange
    if (range && range.length === 2) {
      const [a, b] = range
      emit('select-range', {
        t_start: Math.min(a, b),
        t_end: Math.max(a, b),
      })
    } else {
      emit('select-range', null)
    }
  })
  window.addEventListener('resize', handleResize)
  renderChart()
})

watch(
  () => props.waveform,
  () => {
    renderChart()
  },
)

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  chartInstance?.dispose()
  chartInstance = null
})
</script>

<template>
  <section class="panel-card osc-panel">
    <div class="osc-header">
      <h2 class="panel-title">虚拟示波器 (支持拖拽缩放与 X 轴框选)</h2>
      <button type="button" class="btn-secondary" @click="emit('select-range', null)">
        重置选区
      </button>
    </div>
    <div v-if="!waveform" class="osc-empty">
      上传 CSV 并点击“渲染波形并计算指标”后显示双通道波形
    </div>
    <div ref="chartContainer" class="osc-canvas" :class="{ hidden: !waveform }" />
  </section>
</template>

<style scoped>
.osc-panel {
  display: flex;
  flex-direction: column;
  min-height: 460px;
}
.osc-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.5rem;
}
.osc-empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #64748b;
  border: 1px dashed #334155;
  border-radius: 8px;
}
.osc-canvas {
  width: 100%;
  height: 420px;
}
.hidden {
  display: none;
}
</style>
