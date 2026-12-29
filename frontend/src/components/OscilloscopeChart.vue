<script setup lang="ts">
import * as echarts from 'echarts'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { SelectionRange, WaveformResponse } from '../api/client'
import type { UiTheme } from '../utils/theme'
import { formatSeconds } from '../utils/units'

const props = withDefaults(
  defineProps<{
    waveform: WaveformResponse | null
    selection: SelectionRange | null
    metricsLoading: boolean
    selectionError: string | null
    waveformLoading?: boolean
    theme?: UiTheme
  }>(),
  {
    waveformLoading: false,
    theme: 'parchment',
  },
)

const emit = defineEmits<{
  (e: 'select-range', range: SelectionRange | null): void
}>()

const chartContainer = ref<HTMLDivElement | null>(null)
const interactionMode = ref<'pan' | 'brush'>('pan')

let chartInstance: echarts.ECharts | null = null
let resizeObserver: ResizeObserver | null = null
let resizeFrame = 0
let suppressBrushEvent = false

function scheduleChartResize() {
  if (resizeFrame) return
  resizeFrame = window.requestAnimationFrame(() => {
    resizeFrame = 0
    chartInstance?.resize()
  })
}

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

function resetZoom() {
  chartInstance?.dispatchAction({ type: 'dataZoom', start: 0, end: 100 })
}

interface ChartPalette {
  ch1: string
  ch2: string
  bg: string
  grid: string
  axis: string
  legend: string
  brushBg: string
  brushBorder: string
  tooltipBg: string
  tooltipBorder: string
  zoomBorder: string
  tooltipText: string
  zoomFiller: string
  zoomHandle: string
}

const palette: ChartPalette = {
  ch1: '#F2C230',
  ch2: '#35C4D8',
  bg: '#0C0F10',
  grid: 'rgba(255, 255, 255, 0.07)',
  axis: '#8C949C',
  legend: '#8C949C',
  brushBg: 'rgba(255, 255, 255, 0.08)',
  brushBorder: '#E8EAED',
  tooltipBg: '#1A1D20',
  tooltipText: '#E8EAED',
  zoomFiller: 'rgba(255, 255, 255, 0.08)',
  zoomHandle: '#9AA1A9',
  tooltipBorder: '#2A2E33',
  zoomBorder: 'rgba(255, 255, 255, 0.12)',
}

function renderChart() {
  if (!chartInstance) {
    return
  }

  if (!props.waveform) {
    chartInstance.clear()
    return
  }

  const ch1Color = palette.ch1
  const ch2Color = palette.ch2
  const bgColor = palette.bg
  const gridColor = palette.grid
  const axisLabelColor = palette.axis
  const brushColor = palette.brushBg
  const brushBorder = palette.brushBorder
  const mono = getComputedStyle(document.documentElement).getPropertyValue('--as-mono').trim()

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
      lineStyle: { width: 1.4, color: ch1Color },
      itemStyle: { color: ch1Color },
      data: ch1SeriesData,
    },
  ]

  const yAxes: echarts.YAXisComponentOption[] = [
    {
      type: 'value',
      splitNumber: 8,
      name: 'CH1 (V)',
      nameTextStyle: { color: axisLabelColor, fontFamily: mono, fontSize: 10 },
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: axisLabelColor, fontFamily: mono, fontSize: 10 },
      splitLine: { lineStyle: { color: gridColor } },
    },
  ]

  if (hasCh2 && ch2) {
    series.push({
      name: 'CH2 (V)',
      type: 'line',
      yAxisIndex: 1,
      showSymbol: false,
      sampling: 'lttb',
      lineStyle: { width: 1.4, color: ch2Color },
      itemStyle: { color: ch2Color },
      data: time.map((t, idx) => [t, ch2[idx]]),
    })

    yAxes.push({
      type: 'value',
      name: 'CH2 (V)',
      position: 'right',
      nameTextStyle: { color: axisLabelColor, fontFamily: mono, fontSize: 10 },
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: axisLabelColor, fontFamily: mono, fontSize: 10 },
      splitLine: { show: false },
    })
  }

  chartInstance.setOption(
    {
      animation: false,
      backgroundColor: bgColor,
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'cross' },
        backgroundColor: palette.tooltipBg,
        borderColor: palette.tooltipBorder,
        textStyle: { color: palette.tooltipText, fontFamily: mono },
      },
      legend: { show: false },
      toolbox: { show: false },
      brush: {
        xAxisIndex: 0,
        brushMode: 'single',
        brushType: 'lineX',
        brushStyle: {
          borderWidth: 1,
          color: brushColor,
          borderColor: brushBorder,
        },
      },
      grid: { left: 60, right: hasCh2 ? 60 : 24, top: 48, bottom: 84 },
      xAxis: {
        splitNumber: 10,
        type: 'value',
        name: '时间 (s)',
        nameLocation: 'middle',
        nameGap: 25,
        nameTextStyle: { color: axisLabelColor, fontFamily: mono, fontSize: 10 },
        axisLine: { show: false },
        axisTick: { show: false },
        axisLabel: { color: axisLabelColor, fontFamily: mono, fontSize: 10 },
        splitLine: { lineStyle: { color: gridColor } },
      },
      yAxis: yAxes,
      dataZoom: [
        { type: 'inside', xAxisIndex: 0, filterMode: 'none' },
        {
          type: 'slider',
          xAxisIndex: 0,
          filterMode: 'none',
          bottom: 14,
          height: 22,
          showDataShadow: false,
          borderColor: palette.zoomBorder,
          fillerColor: palette.zoomFiller,
          handleStyle: { color: palette.zoomHandle },
          moveHandleStyle: { color: palette.zoomHandle },
          emphasis: {
            handleStyle: { color: palette.zoomHandle },
            moveHandleStyle: { color: palette.zoomHandle },
          },
          textStyle: { color: axisLabelColor, fontFamily: mono, fontSize: 9 },
        },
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
    scheduleChartResize()
  })
  resizeObserver.observe(chartContainer.value)

  renderChart()
})

watch(
  () => [props.waveform, props.theme] as const,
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
  window.cancelAnimationFrame(resizeFrame)
  resizeFrame = 0
  resizeObserver?.disconnect()
  resizeObserver = null
  chartInstance?.dispose()
  chartInstance = null
})
</script>

<template>
  <section class="panel-card osc-panel">
    <div class="osc-header">
      <h2 class="panel-title osc-title">波形视图</h2>
      <div class="osc-controls">
        <div class="seg-group" role="group" aria-label="波形交互方式">
          <button
            type="button"
            class="seg-btn"
            :class="{ active: interactionMode === 'pan' }"
            :disabled="!waveform"
            @click="setMode('pan')"
          >
            平移缩放
          </button>
          <button
            type="button"
            class="seg-btn"
            :class="{ active: interactionMode === 'brush' }"
            :disabled="!waveform"
            @click="setMode('brush')"
          >
            框选区间
          </button>
        </div>
        <button
          type="button"
          class="btn-secondary"
          :disabled="!waveform || !selection"
          @click="handleClearSelection"
        >
          清除选区
        </button>
        <button type="button" class="btn-secondary" :disabled="!waveform" @click="resetZoom">
          复位
        </button>
      </div>
    </div>

    <div class="osc-status-bar">
      <span v-if="waveform" class="ch-tag"><i class="ch-swatch ch-swatch--ch1" aria-hidden="true" />CH1 (V)</span>
      <span v-if="waveform?.ch2 && waveform.ch2.length === waveform.time.length" class="ch-tag"><i class="ch-swatch ch-swatch--ch2" aria-hidden="true" />CH2 (V)</span>
      <span class="status-selection">{{ selectionText }}</span>
      <span v-if="waveform" class="status-points">
        显示 {{ waveform.returned_points }} / {{ waveform.total_points }} 点
      </span>
      <span v-if="metricsLoading" class="status-loading">指标计算中…</span>
    </div>

    <div v-if="selectionError" class="selection-error" role="alert">
      {{ selectionError }}
    </div>

    <div class="osc-stage" :class="{ 'is-ready': Boolean(waveform), 'is-loading': waveformLoading }">
      <div ref="chartContainer" class="osc-canvas" />
      <div v-if="waveformLoading" class="osc-loading-overlay" role="status" aria-live="polite">
        <span class="btn-spinner" aria-hidden="true" />
        <p>正在解析波形与计算指标…</p>
      </div>
      <div v-else-if="!waveform" class="osc-empty-overlay">
        <div class="empty-card">
          <svg class="empty-mark" width="46" height="16" viewBox="0 0 46 16" aria-hidden="true">
            <path
              d="M1 8c3.5-7 7-7 10.5 0s7 7 10.5 0 7-7 10.5 0 7 7 10.5 0"
              fill="none"
              stroke="currentColor"
              stroke-width="1.2"
              stroke-linecap="round"
            />
          </svg>
          <strong>还没有波形</strong>
          <p>从左侧导入 CSV，或在右上角挑一个示例波形先看看</p>
        </div>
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
  align-items: center;
  gap: 0.45rem;
}
.seg-group {
  display: inline-flex;
  padding: 2px;
  gap: 2px;
  background: var(--as-sub-bg);
  border: 1px solid var(--as-border);
  border-radius: var(--as-radius-sm);
}
.seg-btn {
  border: 1px solid transparent;
  padding: 0.28rem 0.7rem;
  font-family: var(--as-sans);
  font-size: 12px;
  color: var(--as-muted);
  background: transparent;
  border-radius: 6px;
  cursor: pointer;
  transition: background-color 0.16s ease, color 0.16s ease;
}
.seg-btn:hover:not(:disabled):not(.active) {
  color: var(--as-text);
}
.seg-btn.active {
  background: var(--as-card-bg);
  color: var(--as-text);
  font-weight: 500;
  border: 1px solid var(--as-border);
  box-shadow: none;
}
.osc-controls > .btn-secondary {
  padding: 0.3rem 0.7rem;
  font-size: 12px;
}
.osc-controls .btn-secondary:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
.osc-status-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.85rem;
  font-size: 0.8rem;
  color: var(--as-muted);
}
.status-selection {
  color: var(--as-accent);
}
.status-loading {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--as-accent);
}
.selection-error {
  padding: 0.4rem 0.65rem;
  font-size: 0.8rem;
}
.osc-stage {
  background: var(--as-scope-bg);
  color: var(--as-scope-axis);
  position: relative;
  width: 100%;
  height: clamp(300px, 56vh, 600px);
}
.osc-canvas {
  width: 100%;
  height: 100%;
  border-radius: inherit;
}
.osc-empty-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--as-scope-axis);
  background: var(--as-scope-bg);
  pointer-events: none;
}
.osc-empty-overlay .empty-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 18px 24px;
  text-align: center;
}
.empty-mark {
  margin-bottom: 8px;
  color: #8C949C;
}
.osc-empty-overlay strong { color: #D4D8DD; font-size: 15px; font-weight: 500; }
.osc-empty-overlay p { margin: 0; font-size: 12px; color: #8C949C; }
.osc-loading-overlay {
  position: absolute;
  inset: 0;
  z-index: 3;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  border-radius: inherit;
  background: var(--as-scope-bg);
  color: var(--as-scope-axis);
  pointer-events: none;
}
.osc-loading-overlay p {
  margin: 0;
  font-size: 0.8rem;
  color: var(--as-scope-axis);
}
.osc-status-bar {
  font-family: var(--as-mono);
  font-variant-numeric: tabular-nums;
}
</style>
