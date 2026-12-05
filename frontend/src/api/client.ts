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

export interface DistortionEvidence {
  positive_peak_v: number
  negative_peak_v: number
  half_wave_asymmetry_percent: number | null
  upper_flatness_percent: number | null
  lower_flatness_percent: number | null
  zero_crossing_flatness_percent: number | null
}

export interface MetricsResult {
  freq_fundamental: number | null
  vpp: number
  vrms: number
  thd_percent: number | null
  harmonics: HarmonicComponent[]
  gain_db: number | null
  sample_count: number
  distortion?: { ch1: DistortionEvidence; ch2: DistortionEvidence | null } | null
  spectrum_unavailable_reason?: string | null
}

export interface UploadPreviewResponse {
  file_id: string
  filename: string
  columns: string[]
  preview_rows: Record<string, unknown>[]
  total_rows: number
}

export function formatThd(metrics: MetricsResult, digits = 3): string {
  if (metrics.thd_percent == null) return '不可用'
  const orders = (metrics.harmonics ?? []).filter((harmonic) => harmonic.order >= 2)
  const value = `${metrics.thd_percent.toFixed(digits)}%`
  if (orders.length === 0) return `${value}（阶次未知）`
  const first = orders[0]!.order
  const last = orders[orders.length - 1]!.order
  return first === last ? `${value}（仅第 ${first} 阶）` : `${value}（第 ${first}–${last} 阶）`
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
