import { runtime, loadRuntime } from '../utils/runtime'
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import {
  fetchHistory,
  fetchMetrics,
  fetchUploadedCsv,
  fetchWaveform,
  runDiagnosis,
  uploadCsv,
  type ColumnMapping,
  type DiagnosisResponse,
  type HistoryRecord,
  type MetricsResult,
  type SelectionRange,
  type UploadPreviewResponse,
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

/** Snapshot of the data context that produced one AI diagnosis result. */
export interface DiagnosisContext {
  fileId: string | null
  filename: string
  mapping: ColumnMapping | null
  selection: SelectionRange | null
}

function fingerprintOf(context: {
  fileId: string | null
  mapping: ColumnMapping | null
  selection: SelectionRange | null
}): string {
  return JSON.stringify({
    fileId: context.fileId ?? null,
    mapping: context.mapping ?? null,
    selection: context.selection ?? null,
  })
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
  const diagnosisContext = ref<DiagnosisContext | null>(null)
  const diagnosisError = ref<string | null>(null)
  const diagnosisReceivedAt = ref<string | null>(null)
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

  /** Whether a diagnosis can be triggered right now (valid metrics, no request in flight). */
  const canDiagnose = computed<boolean>(() => metrics.value !== null && !diagnosing.value)

  /**
   * True when the displayed diagnosis result belongs to an older file / mapping /
   * selection context than the one currently shown on the workbench.
   */
  const diagnosisIsStale = computed<boolean>(() => {
    if (!diagnosis.value || !diagnosisContext.value) return false
    const current = fingerprintOf({
      fileId: fileId.value,
      mapping: mapping.value,
      selection: selection.value,
    })
    return current !== fingerprintOf(diagnosisContext.value)
  })

  /** Human readable description of the context that produced the current result. */
  const diagnosisContextLabel = computed<string>(() => {
    const context = diagnosisContext.value
    if (!context) return ''
    const parts: string[] = [context.filename || '未命名文件']
    if (context.selection?.t_start != null && context.selection?.t_end != null) {
      parts.push(
        `选区 [${context.selection.t_start.toExponential(3)} s, ` +
          `${context.selection.t_end.toExponential(3)} s]`,
      )
    } else {
      parts.push('全量数据')
    }
    if (context.mapping?.ch1_col) {
      parts.push(`CH1=${context.mapping.ch1_col}`)
    }
    return parts.join(' · ')
  })

  function invalidateResults() {
    contextVersion += 1
    metricsSeq += 1
    waveform.value = null
    metrics.value = null
    selection.value = null
    diagnosis.value = null
    diagnosisContext.value = null
    diagnosisError.value = null
    diagnosisReceivedAt.value = null
    analysisError.value = null
    selectionError.value = null
  }

  function resetWaveform() {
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
  }

  function applyUploadPreview(res: UploadPreviewResponse) {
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
  }

  async function handleUpload(file: File) {
    if (!file.name.toLowerCase().endsWith('.csv')) {
      uploadError.value = '仅支持 .csv 文件'
      return
    }

    if (!runtime.value) await loadRuntime()
    if (!runtime.value) {
      uploadError.value = '无法确认文件存储位置，请稍后重试'
      return
    }
    if (runtime.value.cloud) {
      const hours = runtime.value.hours
      const policy = hours ? `各自保存约 ${hours} 小时后自动清理` : '由管理员手动清理'
      if (!window.confirm(`文件和诊断历史对所有访客可见，${policy}。请仅使用公开样本。确认上传？`)) return
    }
    resetWaveform()
    uploading.value = true
    const ver = contextVersion

    try {
      const res = await uploadCsv(file)
      if (ver === contextVersion) applyUploadPreview(res)
    } catch (err: unknown) {
      if (ver === contextVersion) {
        uploadError.value = extractErrorMessage(err, '上传 CSV 失败')
      }
    } finally {
      if (ver === contextVersion) uploading.value = false
    }
  }

  async function loadCloudFile(cloudFileId: string) {
    resetWaveform()
    uploading.value = true
    const ver = contextVersion

    try {
      const res = await fetchUploadedCsv(cloudFileId)
      if (ver === contextVersion) applyUploadPreview(res)
    } catch (err: unknown) {
      if (ver === contextVersion) {
        uploadError.value = extractErrorMessage(err, '加载波形失败')
      }
    } finally {
      if (ver === contextVersion) uploading.value = false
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
    if (!metrics.value || diagnosing.value) {
      return
    }
    diagnosing.value = true
    diagnosisError.value = null

    const context: DiagnosisContext = {
      fileId: fileId.value,
      filename: filename.value || 'waveform.csv',
      mapping: { ...mapping.value },
      selection: selection.value ? { ...selection.value } : null,
    }

    try {
      // A result in flight keeps its own context snapshot: if the user switches
      // file / mapping / selection meanwhile, the panel marks the result stale
      // instead of silently attributing it to the new context.
      diagnosis.value = await runDiagnosis({
        file_id: context.fileId,
        filename: context.filename,
        mapping: context.mapping,
        selection: context.selection,
        metrics: metrics.value,
        circuit_context: circuitContext.value,
      })
      diagnosisContext.value = context
      diagnosisReceivedAt.value = new Date().toISOString()
    } catch (err: unknown) {
      diagnosisError.value = extractErrorMessage(err, 'AI 诊断请求失败')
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
      errorMessage.value = extractErrorMessage(err, '加载历史记录失败')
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
    diagnosisContext,
    diagnosisError,
    diagnosisReceivedAt,
    diagnosisIsStale,
    diagnosisContextLabel,
    canDiagnose,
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
    resetWaveform,
    handleUpload,
    loadCloudFile,
    applyMapping,
    loadWaveformAndMetrics,
    updateSelection,
    clearSelection,
    triggerDiagnosis,
    loadHistory,
  }
})
