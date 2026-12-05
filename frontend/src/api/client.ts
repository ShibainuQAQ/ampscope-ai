import axios from 'axios'

export interface ColumnMapping {
  time_col: string
  ch1_col: string
  ch2_col?: string | null
  time_scale: number
  ch1_scale: number
  ch2_scale: number
}

export interface SelectionRange {
  t_start?: number | null
  t_end?: number | null
}

export interface HarmonicComponent {
  order: number
  frequency_hz: number
  amplitude_v: number
}

export interface MetricsResult {
  freq_fundamental: number
  vpp: number
  vrms: number
  thd_percent: number
  harmonics: HarmonicComponent[]
  gain_db: number | null
  sample_count: number
}

export interface UploadPreviewResponse {
  file_id: string
  filename: string
  columns: string[]
  preview_rows: Record<string, unknown>[]
  total_rows: number
}

export interface WaveformResponse {
  time: number[]
  ch1: number[]
  ch2: number[] | null
  total_points: number
  returned_points: number
}

export interface DiagnosisResponse {
  summary: string
  model: string
  is_mock: boolean
  history_id: number | null
}

export interface HistoryRecord {
  id: number
  created_at: string
  filename: string
  mapping: ColumnMapping | null
  metrics: MetricsResult
  diagnosis: string
  model: string
}

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
})

export async function uploadCsv(file: File): Promise<UploadPreviewResponse> {
  const formData = new FormData()
  formData.append('file', file)
  const { data } = await api.post<UploadPreviewResponse>('/upload', formData)
  return data
}

export async function fetchWaveform(payload: {
  file_id: string
  mapping: ColumnMapping
  selection?: SelectionRange | null
  max_points?: number
}): Promise<WaveformResponse> {
  const { data } = await api.post<WaveformResponse>('/analysis/waveform', payload)
  return data
}

export async function fetchMetrics(payload: {
  file_id: string
  mapping: ColumnMapping
  selection?: SelectionRange | null
}): Promise<MetricsResult> {
  const { data } = await api.post<MetricsResult>('/analysis/metrics', payload)
  return data
}

export async function runDiagnosis(payload: {
  file_id?: string | null
  filename: string
  mapping?: ColumnMapping | null
  selection?: SelectionRange | null
  metrics: MetricsResult
  circuit_context?: string
}): Promise<DiagnosisResponse> {
  const { data } = await api.post<DiagnosisResponse>('/diagnosis', payload)
  return data
}

export async function fetchHistory(limit = 50): Promise<HistoryRecord[]> {
  const { data } = await api.get<HistoryRecord[]>('/history', { params: { limit } })
  return data
}

export async function fetchHistoryDetail(recordId: number): Promise<HistoryRecord> {
  const { data } = await api.get<HistoryRecord>(`/history/${recordId}`)
  return data
}
