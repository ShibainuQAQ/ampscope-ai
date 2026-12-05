<script setup lang="ts">
import * as echarts from 'echarts'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { SelectionRange, WaveformResponse } from '../api/client'
import { formatSeconds } from '../utils/units'

const props = defineProps<{
  waveform: WaveformResponse | null
  selection: SelectionRange | null
  metricsLoading: boolean
  selectionError: string | null
}>()

const emit = defineEmits<{
  (e: 'select-range', range: SelectionRange | null): void
}>()

const chartContainer = ref<HTMLDivElement | null>(null)
const interactionMode = ref<'pan' | 'brush'>('pan')

let chartInstance: echarts.ECharts | null = null
let resizeObserver: ResizeObserver | null = null
let suppressBrushEvent = false

interface BrushArea {
  coordRange?: [number, number]
}

interface BrushEventPayload {
  areas?: BrushArea[]
}

const selectionText = computed(() => {
  if (props.selection?.t_start != null && props.selection?.t_end != null) {
    const dt = props.selection.t_end - props.selection.t_start
    return `当前选区：${formatSeconds(props.selection.t_start)} ~ ${formatSeconds(props.selection.t_end)}（Δt = ${formatSeconds(dt)}）`
  }
  return '全量数据'
})

function applyInteractionMode() {
  if (!chartInstance || !props.waveform) {
    return
  }
  if (interactionMode.value === 'brush') {
    chartInstance.dispatchAction({
      type: 'takeGlobalCursor',
      key: 'brush',
      brushOption: {
        brushType: 'lineX',
        brushMode: 'single',
      },
    })
  } else {
    chartInstance.dispatchAction({
      type: 'takeGlobalCursor',
      key: 'brush',
      brushOption: {
        brushType: false,
      },
    })
  }
}

function setMode(mode: 'pan' | 'brush') {
  interactionMode.value = mode
  applyInteractionMode()
}

function clearBrushVisual() {
  if (!chartInstance) {
    return
  }
  suppressBrushEvent = true
  try {
    chartInstance.dispatchAction({
      type: 'brush',
      areas: [],
    })
  } finally {
    suppressBrushEvent = false
  }
}

function handleClearSelection() {
  clearBrushVisual()
  emit('select-range', null)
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
  const hasCh2 = Boolean(ch2 && ch2.length === time.length)
  const ch1SeriesData = time.map((t, idx) => [t, ch1[idx]])

  const series: echarts.SeriesOption[] = [
    {
      name: 'CH1 (V)',
      type: 'line',
      yAxisIndex: 0,
      showSymbol: false,
      sampling: 'lttb',
      lineStyle: { width: 1.6, color: '#38bdf8' },
      data: ch1SeriesData,
    },
  ]

  const yAxes: echarts.YAXisComponentOption[] = [
    {
      type: 'value',
      name: 'CH1 (V)',
      nameTextStyle: { color: '#38bdf8' },
      axisLine: { show: true, lineStyle: { color: '#38bdf8' } },
      axisLabel: { color: '#38bdf8' },
      splitLine: { lineStyle: { color: '#1e293b' } },
    },
  ]

  if (hasCh2 && ch2) {
    series.push({
      name: 'CH2 (V)',
      type: 'line',
      yAxisIndex: 1,
      showSymbol: false,
      sampling: 'lttb',
      lineStyle: { width: 1.6, color: '#facc15' },
      data: time.map((t, idx) => [t, ch2[idx]]),
    })

    yAxes.push({
      type: 'value',
      name: 'CH2 (V)',
      position: 'right',
      nameTextStyle: { color: '#facc15' },
      axisLine: { show: true, lineStyle: { color: '#facc15' } },
      axisLabel: { color: '#facc15' },
      splitLine: { show: false },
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
        data: hasCh2 ? ['CH1 (V)', 'CH2 (V)'] : ['CH1 (V)'],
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
      grid: { left: 60, right: hasCh2 ? 60 : 24, top: 44, bottom: 72 },
      xAxis: {
        type: 'value',
        name: 'Time (s)',
        axisLabel: { color: '#94a3b8' },
        splitLine: { lineStyle: { color: '#1e293b' } },
      },
      yAxis: yAxes,
      dataZoom: [
        { type: 'inside', xAxisIndex: 0, filterMode: 'none' },
        { type: 'slider', xAxisIndex: 0, filterMode: 'none', bottom: 14 },
      ],
      series,
    },
    true,
  )

  applyInteractionMode()
}

onMounted(() => {
  if (!chartContainer.value) {
    return
  }
  chartInstance = echarts.init(chartContainer.value)

  chartInstance.on('brushEnd', (rawParams: unknown) => {
    const params = rawParams as BrushEventPayload
    const range = params.areas?.[0]?.coordRange
    if (range && range.length === 2) {
      const [a, b] = range
      if (Number.isFinite(a) && Number.isFinite(b) && Math.abs(b - a) > 0) {
        emit('select-range', {
          t_start: Math.min(a, b),
          t_end: Math.max(a, b),
        })
      }
    }
  })

  chartInstance.on('brush', (rawParams: unknown) => {
    if (suppressBrushEvent) {
      return
    }
    const params = rawParams as BrushEventPayload
    if (Array.isArray(params.areas) && params.areas.length === 0 && props.selection !== null) {
      emit('select-range', null)
    }
  })

  resizeObserver = new ResizeObserver(() => {
    chartInstance?.resize()
  })
  resizeObserver.observe(chartContainer.value)

  renderChart()
})

watch(
  () => props.waveform,
  () => {
    renderChart()
  },
)

watch(
  () => props.selection,
  (val) => {
    if (val === null) {
      clearBrushVisual()
    }
  },
)

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  resizeObserver = null
  chartInstance?.dispose()
  chartInstance = null
})
</script>

<template>
  <section class="panel-card osc-panel">
    <div class="osc-header">
      <h2 class="panel-title osc-title">虚拟示波器</h2>
      <div class="osc-controls">
        <button
          type="button"
          class="btn-secondary"
          :class="{ active: interactionMode === 'pan' }"
          :disabled="!waveform"
          @click="setMode('pan')"
        >
          缩放/平移
        </button>
        <button
          type="button"
          class="btn-secondary"
          :class="{ active: interactionMode === 'brush' }"
          :disabled="!waveform"
          @click="setMode('brush')"
        >
          框选
        </button>
        <button
          type="button"
          class="btn-secondary"
          :disabled="!waveform || !selection"
          @click="handleClearSelection"
        >
          清除选区
        </button>
      </div>
    </div>

    <div class="osc-status-bar">
      <span class="status-selection">{{ selectionText }}</span>
      <span v-if="waveform" class="status-points">
        显示 {{ waveform.returned_points }} / {{ waveform.total_points }} 点
      </span>
      <span v-if="metricsLoading" class="status-loading">指标计算中…</span>
    </div>

    <div v-if="selectionError" class="selection-error" role="alert">
      {{ selectionError }}
    </div>

    <div class="osc-stage">
      <div ref="chartContainer" class="osc-canvas" />
      <div v-if="!waveform" class="osc-empty-overlay">
        上传 CSV 并点击“应用映射并渲染波形”后显示波形
      </div>
    </div>
  </section>
</template>

<style scoped>
.osc-panel {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}
.osc-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}
.osc-title {
  margin-bottom: 0;
}
.osc-controls {
  display: flex;
  gap: 0.45rem;
}
.btn-secondary.active {
  background: #0284c7;
  border-color: #38bdf8;
  color: #ffffff;
}
.btn-secondary:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
.osc-status-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.85rem;
  font-size: 0.8rem;
  color: #94a3b8;
}
.status-selection {
  color: #38bdf8;
}
.status-loading {
  color: #fbbf24;
}
.selection-error {
  background: #7f1d1d;
  border: 1px solid #ef4444;
  color: #fecaca;
  border-radius: 6px;
  padding: 0.4rem 0.65rem;
  font-size: 0.8rem;
}
.osc-stage {
  position: relative;
  width: 100%;
  height: 420px;
}
.osc-canvas {
  width: 100%;
  height: 420px;
}
.osc-empty-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #64748b;
  background: rgba(11, 17, 32, 0.85);
  border: 1px dashed #334155;
  border-radius: 8px;
  pointer-events: none;
}
</style>
