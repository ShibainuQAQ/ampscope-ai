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

export const useSessionStore = defineStore('session', () => {
  const fileId = ref<string | null>(null)
  const filename = ref<string>('')
  const columns = ref<string[]>([])
  const previewRows = ref<Record<string, unknown>[]>([])
  const totalRows = ref<number>(0)

  const mapping = ref<ColumnMapping>({
    time_col: '',
    ch1_col: '',
    ch2_col: null,
    time_scale: 1,
    ch1_scale: 1,
    ch2_scale: 1,
  })

  const selection = ref<SelectionRange | null>(null)
  const waveform = ref<WaveformResponse | null>(null)
  const metrics = ref<MetricsResult | null>(null)
  const diagnosis = ref<DiagnosisResponse | null>(null)
  const circuitContext = ref<string>('')
  const historyList = ref<HistoryRecord[]>([])

  const loading = ref<boolean>(false)
  const diagnosing = ref<boolean>(false)
  const errorMessage = ref<string | null>(null)

  async function handleUpload(file: File) {
    loading.value = true
    errorMessage.value = null
    try {
      const res = await uploadCsv(file)
      fileId.value = res.file_id
      filename.value = res.filename
      columns.value = res.columns
      previewRows.value = res.preview_rows
      totalRows.value = res.total_rows
      selection.value = null
      waveform.value = null
      metrics.value = null
      diagnosis.value = null

      mapping.value = {
        time_col: res.columns[0] ?? '',
        ch1_col: res.columns[1] ?? res.columns[0] ?? '',
        ch2_col: res.columns[2] ?? null,
        time_scale: 1,
        ch1_scale: 1,
        ch2_scale: 1,
      }
    } catch (err: unknown) {
      errorMessage.value = err instanceof Error ? err.message : '上传 CSV 失败'
    } finally {
      loading.value = false
    }
  }

  async function loadWaveformAndMetrics() {
    if (!fileId.value || !mapping.value.time_col || !mapping.value.ch1_col) {
      return
    }
    loading.value = true
    errorMessage.value = null
    try {
      const [wf, met] = await Promise.all([
        fetchWaveform({
          file_id: fileId.value,
          mapping: mapping.value,
        }),
        fetchMetrics({
          file_id: fileId.value,
          mapping: mapping.value,
          selection: selection.value,
        }),
      ])
      waveform.value = wf
      metrics.value = met
    } catch (err: unknown) {
      errorMessage.value = err instanceof Error ? err.message : '波形加载或指标计算失败'
    } finally {
      loading.value = false
    }
  }

  async function updateSelection(range: SelectionRange | null) {
    selection.value = range
    if (!fileId.value || !mapping.value.time_col || !mapping.value.ch1_col) {
      return
    }
    loading.value = true
    errorMessage.value = null
    try {
      metrics.value = await fetchMetrics({
        file_id: fileId.value,
        mapping: mapping.value,
        selection: range,
      })
    } catch (err: unknown) {
      errorMessage.value = err instanceof Error ? err.message : '选区指标计算失败'
    } finally {
      loading.value = false
    }
  }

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
    selection,
    waveform,
    metrics,
    diagnosis,
    circuitContext,
    historyList,
    loading,
    diagnosing,
    errorMessage,
    handleUpload,
    loadWaveformAndMetrics,
    updateSelection,
    triggerDiagnosis,
    loadHistory,
  }
})
