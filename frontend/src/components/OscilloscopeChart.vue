<script setup lang="ts">
import * as echarts from 'echarts'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { SelectionRange, WaveformResponse } from '../api/client'
import type { UiTheme } from '../utils/frost'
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
    theme: 'claude',
  },
)

const emit = defineEmits<{
  (e: 'select-range', range: SelectionRange | null): void
}>()

const chartContainer = ref<HTMLDivElement | null>(null)
const interactionMode = ref<'pan' | 'brush'>('pan')

let chartInstance: echarts.ECharts | null = null
let resizeObserver: ResizeObserver | null = null
let resizeTimer = 0
let suppressBrushEvent = false

/**
 * Delay chart resizes until the layout change settles. The data-source
 * sidebar toggles the grid track width, which would otherwise trigger a
 * burst of ECharts resizes while the full-screen ambient background and
 * panel backdrop filters are still repainting.
 */
function scheduleChartResize() {
  window.clearTimeout(resizeTimer)
  resizeTimer = window.setTimeout(() => {
    if (!chartInstance || !chartContainer.value) return
    const rect = chartContainer.value.getBoundingClientRect()
    if (rect.width < 2 || rect.height < 2) return
    if (
      chartInstance.getWidth() === Math.round(rect.width) &&
      chartInstance.getHeight() === Math.round(rect.height)
    ) {
      return
    }
    chartInstance.resize()
  }, 90)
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

const CHART_PALETTES: Record<
  UiTheme,
  {
    ch1: string
    ch2: string
    bg: string
    grid: string
    axis: string
    legend: string
    brushBg: string
    brushBorder: string
    tooltipBg: string
    tooltipText: string
  }
> = {
  claude: {
    ch1: '#D08B5B',
    ch2: '#93A78C',
    bg: '#12100E',
    grid: '#2A241E',
    axis: '#8E8273',
    legend: '#C9BDAC',
    brushBg: 'rgba(208, 139, 91, 0.12)',
    brushBorder: '#D08B5B',
    tooltipBg: '#1A1613',
    tooltipText: '#EDE5D8',
  },
  parchment: {
    ch1: '#B85435',
    ch2: '#5C548A',
    bg: '#F8F6F0',
    grid: '#E6E1D6',
    axis: '#6E685F',
    legend: '#1A1917',
    brushBg: 'rgba(201, 100, 66, 0.16)',
    brushBorder: '#B85435',
    tooltipBg: '#FCFBF8',
    tooltipText: '#1A1917',
  },
  graphite: {
    ch1: '#9ed9bc',
    ch2: '#E8B64A',
    bg: '#111719',
    grid: '#293335',
    axis: '#a1b0a9',
    legend: '#ecf1ee',
    brushBg: 'rgba(158, 217, 188, 0.16)',
    brushBorder: '#9ed9bc',
    tooltipBg: '#1c2225',
    tooltipText: '#ecf1ee',
  },
  ocean: {
    ch1: '#67e8f9',
    ch2: '#c4b5fd',
    bg: 'transparent',
    grid: 'rgba(148, 178, 255, 0.14)',
    axis: '#8b9cc4',
    legend: '#eef3ff',
    brushBg: 'rgba(103, 232, 249, 0.18)',
    brushBorder: '#67e8f9',
    tooltipBg: 'rgba(9, 15, 30, 0.94)',
    tooltipText: '#eef3ff',
  },
}

function renderChart() {
  if (!chartInstance) {
    return
  }

  if (!props.waveform) {
    chartInstance.clear()
    return
  }

  const palette = CHART_PALETTES[props.theme ?? 'claude']
  const ch1Color = palette.ch1
  const ch2Color = palette.ch2
  const bgColor = palette.bg
  const gridColor = palette.grid
  const axisLabelColor = palette.axis
  const legendColor = palette.legend
  const brushColor = palette.brushBg
  const brushBorder = palette.brushBorder
  const mono = "'JetBrains Mono', 'Cascadia Mono', Consolas, ui-monospace, monospace"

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
        borderColor: gridColor,
        textStyle: { color: palette.tooltipText, fontFamily: mono },
      },
      legend: {
        top: 6,
        data: hasCh2 ? ['CH1 (V)', 'CH2 (V)'] : ['CH1 (V)'],
        textStyle: { color: legendColor, fontFamily: mono, fontSize: 10 },
        itemWidth: 14,
        itemHeight: 2,
      },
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
          borderColor: gridColor,
          fillerColor: 'rgba(208, 139, 91, 0.12)',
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
  window.clearTimeout(resizeTimer)
  resizeTimer = 0
  resizeObserver?.disconnect()
  resizeObserver = null
  chartInstance?.dispose()
  chartInstance = null
})
</script>

<template>
  <section class="panel-card osc-panel">
    <div class="osc-header">
      <h2 class="panel-title osc-title"><span class="panel-index">04</span>示波器</h2>
      <div class="osc-controls">
        <button type="button" class="btn-secondary" :disabled="!waveform" @click="resetZoom">复位缩放</button>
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
          <strong>等待波形输入</strong>
          <p>打开 CSV 或从工具栏载入内置样本</p>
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
  gap: 0.4rem;
}
.osc-controls .btn-secondary {
  border-color: transparent;
  background: transparent;
  color: var(--as-muted);
  padding: 6px 8px;
  font-family: var(--as-mono);
  font-size: 10.5px;
  letter-spacing: 0.04em;
}
.osc-controls .btn-secondary:hover:not(:disabled) {
  border-color: transparent;
  color: var(--as-text);
  text-decoration: underline;
  text-underline-offset: 3px;
}
.osc-controls .btn-secondary.active {
  background: transparent;
  border-color: transparent;
  color: var(--as-accent-soft);
  text-decoration: underline;
  text-underline-offset: 3px;
}
.btn-secondary.active {
  background: transparent;
  border-color: transparent;
  color: var(--as-accent-soft);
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
  color: var(--as-muted);
}
.status-selection {
  color: var(--as-accent-soft);
}
.status-loading {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--as-accent-soft);
}
.selection-error {
  background: #7f1d1d;
  border: 1px solid #ef4444;
  color: #fecaca;
  border-radius: 8px;
  padding: 0.4rem 0.65rem;
  font-size: 0.8rem;
  animation: shake-in 0.4s ease both;
}
.osc-stage {
  position: relative;
  width: 100%;
  height: clamp(300px, 56vh, 600px);
  border: 1px solid var(--as-border);
  border-radius: 8px;
  overflow: hidden;
  background: var(--as-input-bg);
  transition: border-color 0.18s ease;
}
.osc-stage:hover {
  border-color: var(--as-border-strong);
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
  color: var(--as-muted);
  background: var(--as-input-bg);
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
  color: color-mix(in srgb, var(--as-muted) 78%, transparent);
}
.osc-empty-overlay strong { color: var(--as-text-sec); font-size: 15px; font-weight: 500; }
.osc-empty-overlay p { margin: 0; font-size: 12px; color: var(--as-muted); }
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
  background: var(--as-input-bg);
  color: var(--as-muted);
  pointer-events: none;
  animation: fade-in-soft 0.2s ease both;
}
.osc-loading-overlay p {
  margin: 0;
  font-size: 0.8rem;
  color: var(--as-muted);
}
</style>
