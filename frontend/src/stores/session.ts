import { defineStore } from 'pinia'
import { ref } from 'vue'
import {
  fetchHistory,
  fetchMetrics,
  fetchWaveform,
  runDiagnosis,
  uploadCsv,
  type ColumnMapping,
  type DiagnosisResponse,
  type HistoryRecord,
  type MetricsResult,
  type SelectionRange,
  type WaveformResponse,
} from '../api/client'
import { extractErrorMessage } from '../api/errors'
import { validateMapping } from '../utils/mapping'
import { guessScaleFromHeader, guessTimeColumn } from '../utils/units'

let contextVersion = 0
let metricsSeq = 0

function createEmptyMapping(): ColumnMapping {
  return {
    time_col: '',
    ch1_col: '',
    ch2_col: null,
    time_scale: 1,
    ch1_scale: 1,
    ch2_scale: 1,
  }
}

export const useSessionStore = defineStore('session', () => {
  const fileId = ref<string | null>(null)
  const filename = ref<string>('')
  const columns = ref<string[]>([])
  const previewRows = ref<Record<string, unknown>[]>([])
  const totalRows = ref<number>(0)

  const mapping = ref<ColumnMapping>(createEmptyMapping())
  const draftMapping = ref<ColumnMapping>(createEmptyMapping())
  const mappingApplied = ref<boolean>(false)

  const selection = ref<SelectionRange | null>(null)
  const waveform = ref<WaveformResponse | null>(null)
  const metrics = ref<MetricsResult | null>(null)
  const diagnosis = ref<DiagnosisResponse | null>(null)
  const circuitContext = ref<string>('')
  const historyList = ref<HistoryRecord[]>([])

  const loading = ref<boolean>(false)
  const uploading = ref<boolean>(false)
  const waveformLoading = ref<boolean>(false)
  const metricsLoading = ref<boolean>(false)
  const diagnosing = ref<boolean>(false)

  const errorMessage = ref<string | null>(null)
  const uploadError = ref<string | null>(null)
  const analysisError = ref<string | null>(null)
  const selectionError = ref<string | null>(null)

  function invalidateResults() {
    contextVersion += 1
    metricsSeq += 1
    waveform.value = null
    metrics.value = null
    selection.value = null
    diagnosis.value = null
    analysisError.value = null
    selectionError.value = null
  }

  async function handleUpload(file: File) {
    if (!file.name.toLowerCase().endsWith('.csv')) {
      uploadError.value = '仅支持 .csv 文件'
      return
    }

    invalidateResults()
    fileId.value = null
    filename.value = ''
    columns.value = []
    previewRows.value = []
    totalRows.value = 0
    mapping.value = createEmptyMapping()
    draftMapping.value = createEmptyMapping()
    mappingApplied.value = false
    uploadError.value = null
    uploading.value = true

    const ver = contextVersion

    try {
      const res = await uploadCsv(file)
      if (ver !== contextVersion) {
        return
      }

      fileId.value = res.file_id
      filename.value = res.filename
      columns.value = res.columns
      previewRows.value = res.preview_rows
      totalRows.value = res.total_rows

      if (res.columns.length < 2) {
        uploadError.value = '至少需要时间列和一个通道列'
        draftMapping.value = {
          time_col: res.columns[0] ?? '',
          ch1_col: '',
          ch2_col: null,
          time_scale: 1,
          ch1_scale: 1,
          ch2_scale: 1,
        }
        return
      }

      const timeIdx = guessTimeColumn(res.columns)
      const timeCol = res.columns[timeIdx] ?? res.columns[0] ?? ''
      const otherCols = res.columns.filter((_, idx) => idx !== timeIdx)
      const ch1Col = otherCols[0] ?? ''
      const ch2Col = otherCols[1] ?? null

      draftMapping.value = {
        time_col: timeCol,
        ch1_col: ch1Col,
        ch2_col: ch2Col,
        time_scale: guessScaleFromHeader(timeCol, 'time') ?? 1,
        ch1_scale: ch1Col ? (guessScaleFromHeader(ch1Col, 'volt') ?? 1) : 1,
        ch2_scale: ch2Col ? (guessScaleFromHeader(ch2Col, 'volt') ?? 1) : 1,
      }
    } catch (err: unknown) {
      if (ver === contextVersion) {
        uploadError.value = extractErrorMessage(err, '上传 CSV 失败')
      }
    } finally {
      if (ver === contextVersion) {
        uploading.value = false
      }
    }
  }

  async function applyMapping() {
    if (!fileId.value) {
      analysisError.value = '请先上传 CSV 文件'
      return
    }

    const errors = validateMapping(draftMapping.value, columns.value)
    if (errors.length > 0) {
      analysisError.value = errors.join('；')
      return
    }

    mapping.value = { ...draftMapping.value }
    invalidateResults()
    mappingApplied.value = true
    waveformLoading.value = true
    metricsLoading.value = true

    const ver = contextVersion
    const seq = ++metricsSeq

    try {
      const [wfResult, metResult] = await Promise.allSettled([
        fetchWaveform({
          file_id: fileId.value,
          mapping: mapping.value,
          max_points: 4000,
        }),
        fetchMetrics({
          file_id: fileId.value,
          mapping: mapping.value,
          selection: null,
        }),
      ])

      if (ver !== contextVersion) {
        return
      }

      const errorsCollected: string[] = []

      if (wfResult.status === 'fulfilled') {
        waveform.value = wfResult.value
      } else {
        errorsCollected.push(extractErrorMessage(wfResult.reason, '波形加载失败'))
      }

      if (seq === metricsSeq) {
        if (metResult.status === 'fulfilled') {
          metrics.value = metResult.value
        } else {
          errorsCollected.push(extractErrorMessage(metResult.reason, '全量指标计算失败'))
        }
      }

      if (errorsCollected.length > 0) {
        analysisError.value = errorsCollected[0] ?? '波形加载或指标计算失败'
      }
    } finally {
      if (ver === contextVersion) {
        waveformLoading.value = false
        if (seq === metricsSeq) {
          metricsLoading.value = false
        }
      }
    }
  }

  async function updateSelection(range: SelectionRange | null) {
    let normalized: SelectionRange | null = null
    if (range && range.t_start != null && range.t_end != null) {
      const minT = Math.min(range.t_start, range.t_end)
      const maxT = Math.max(range.t_start, range.t_end)
      if (Number.isFinite(minT) && Number.isFinite(maxT) && maxT - minT > 0) {
        normalized = { t_start: minT, t_end: maxT }
      }
    }

    if (normalized === null && selection.value === null && metrics.value !== null) {
      return
    }

    selection.value = normalized
    if (!fileId.value || !mappingApplied.value || !mapping.value.time_col || !mapping.value.ch1_col) {
      return
    }

    metrics.value = null
    selectionError.value = null
    metricsLoading.value = true

    const ver = contextVersion
    const seq = ++metricsSeq

    try {
      const res = await fetchMetrics({
        file_id: fileId.value,
        mapping: mapping.value,
        selection: normalized,
      })
      if (ver === contextVersion && seq === metricsSeq) {
        metrics.value = res
      }
    } catch (err: unknown) {
      if (ver === contextVersion && seq === metricsSeq) {
        selectionError.value = extractErrorMessage(err, '选区指标计算失败')
      }
    } finally {
      if (ver === contextVersion && seq === metricsSeq) {
        metricsLoading.value = false
      }
    }
  }

  function clearSelection() {
    return updateSelection(null)
  }

  const loadWaveformAndMetrics = applyMapping

  async function triggerDiagnosis() {
    if (!metrics.value) {
      return
    }
    diagnosing.value = true
    errorMessage.value = null
    try {
      diagnosis.value = await runDiagnosis({
        file_id: fileId.value,
        filename: filename.value || 'waveform.csv',
        mapping: mapping.value,
        selection: selection.value,
        metrics: metrics.value,
        circuit_context: circuitContext.value,
      })
    } catch (err: unknown) {
      errorMessage.value = err instanceof Error ? err.message : 'AI 诊断请求失败'
    } finally {
      diagnosing.value = false
    }
  }

  async function loadHistory() {
    loading.value = true
    errorMessage.value = null
    try {
      historyList.value = await fetchHistory()
    } catch (err: unknown) {
      errorMessage.value = err instanceof Error ? err.message : '加载历史记录失败'
    } finally {
      loading.value = false
    }
  }

  return {
    fileId,
    filename,
    columns,
    previewRows,
    totalRows,
    mapping,
    draftMapping,
    mappingApplied,
    selection,
    waveform,
    metrics,
    diagnosis,
    circuitContext,
    historyList,
    loading,
    uploading,
    waveformLoading,
    metricsLoading,
    diagnosing,
    errorMessage,
    uploadError,
    analysisError,
    selectionError,
    invalidateResults,
    handleUpload,
    applyMapping,
    loadWaveformAndMetrics,
    updateSelection,
    clearSelection,
    triggerDiagnosis,
    loadHistory,
  }
})
