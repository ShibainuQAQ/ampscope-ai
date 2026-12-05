import type { MetricsResult } from '../api/client'

export interface SafeHarmonic {
  order: number
  frequencyHz: number | null
  amplitudeV: number | null
}

export interface SafeDistortionEvidence {
  positivePeakV: number | null
  negativePeakV: number | null
  halfWaveAsymmetryPercent: number | null
  upperFlatnessPercent: number | null
  lowerFlatnessPercent: number | null
  zeroCrossingFlatnessPercent: number | null
}

export interface SafeMetrics {
  freqFundamental: number | null
  vpp: number | null
  vrms: number | null
  thdPercent: number | null
  thdText: string
  gainDb: number | null
  sampleCount: number | null
  harmonics: SafeHarmonic[]
  distortion: { ch1: SafeDistortionEvidence | null; ch2: SafeDistortionEvidence | null } | null
  spectrumUnavailableReason: string | null
}

export const THD_UNAVAILABLE_REASONS: Record<string, string> = {
  ambiguous_fundamental: '基频不唯一，无法确定谐波阶次',
  too_few_samples: '采样点不足',
  too_few_cycles_for_thd: '窗口内完整周期不足',
  near_dc: '信号接近直流',
}

export const UNAVAILABLE = '不可用'

function isRecord(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
}

/** Convert any persisted value to a finite number, or null when unavailable. */
export function toFiniteNumber(value: unknown): number | null {
  if (value === null || value === undefined || typeof value === 'boolean') return null
  if (typeof value === 'number') return Number.isFinite(value) ? value : null
  if (typeof value === 'string') {
    const parsed = Number(value.trim())
    return Number.isFinite(parsed) ? parsed : null
  }
  return null
}

/** Format a possibly-missing number; renders "不可用" for absent values. */
export function formatNumber(
  value: unknown,
  digits: number,
  unit = '',
  unavailable: string = UNAVAILABLE,
): string {
  const number = toFiniteNumber(value)
  if (number === null) return unavailable
  const formatted = number.toFixed(digits)
  return unit ? `${formatted} ${unit}` : formatted
}

function normalizeDistortionEvidence(raw: unknown): SafeDistortionEvidence | null {
  if (!isRecord(raw)) return null
  return {
    positivePeakV: toFiniteNumber(raw.positive_peak_v),
    negativePeakV: toFiniteNumber(raw.negative_peak_v),
    halfWaveAsymmetryPercent: toFiniteNumber(raw.half_wave_asymmetry_percent),
    upperFlatnessPercent: toFiniteNumber(raw.upper_flatness_percent),
    lowerFlatnessPercent: toFiniteNumber(raw.lower_flatness_percent),
    zeroCrossingFlatnessPercent: toFiniteNumber(raw.zero_crossing_flatness_percent),
  }
}

function formatThd(metrics: Record<string, unknown>): string {
  const thd = toFiniteNumber(metrics.thd_percent)
  if (thd === null) {
    const reason = metrics.spectrum_unavailable_reason
    if (typeof reason === 'string' && reason) {
      return `${UNAVAILABLE}（${THD_UNAVAILABLE_REASONS[reason] ?? reason}）`
    }
    return UNAVAILABLE
  }

  const orders = normalizeHarmonics(metrics.harmonics)
    .map((harmonic) => harmonic.order)
    .filter((order) => order >= 2)
  const value = `${thd.toFixed(3)}%`
  if (orders.length === 0) return `${value}（阶次未知）`
  const first = Math.min(...orders)
  const last = Math.max(...orders)
  return first === last ? `${value}（仅第 ${first} 阶）` : `${value}（第 ${first}–${last} 阶）`
}

function normalizeHarmonics(raw: unknown): SafeHarmonic[] {
  if (!Array.isArray(raw)) return []
  return raw
    .map((item): SafeHarmonic | null => {
      if (!isRecord(item)) return null
      const order = toFiniteNumber(item.order)
      if (order === null) return null
      return {
        order: Math.trunc(order),
        frequencyHz: toFiniteNumber(item.frequency_hz),
        amplitudeV: toFiniteNumber(item.amplitude_v),
      }
    })
    .filter((item): item is SafeHarmonic => item !== null)
    .sort((a, b) => a.order - b.order)
}

/**
 * Normalize a persisted (possibly legacy / partial) metrics object into a
 * render-safe shape. Returns null when the record simply has no metrics.
 */
export function normalizeMetrics(raw: unknown): SafeMetrics | null {
  if (!isRecord(raw) || Object.keys(raw).length === 0) return null

  const distortionRaw = raw.distortion
  let distortion: SafeMetrics['distortion'] = null
  if (isRecord(distortionRaw)) {
    const ch1 = normalizeDistortionEvidence(distortionRaw.ch1)
    const ch2 = normalizeDistortionEvidence(distortionRaw.ch2)
    distortion = ch1 || ch2 ? { ch1, ch2 } : null
  }

  return {
    freqFundamental: toFiniteNumber(raw.freq_fundamental),
    vpp: toFiniteNumber(raw.vpp),
    vrms: toFiniteNumber(raw.vrms),
    thdPercent: toFiniteNumber(raw.thd_percent),
    thdText: formatThd(raw),
    gainDb: toFiniteNumber(raw.gain_db),
    sampleCount: toFiniteNumber(raw.sample_count),
    harmonics: normalizeHarmonics(raw.harmonics),
    distortion,
    spectrumUnavailableReason:
      typeof raw.spectrum_unavailable_reason === 'string' && raw.spectrum_unavailable_reason
        ? raw.spectrum_unavailable_reason
        : null,
  }
}

/** Safe THD formatter for a possibly-partial persisted metrics object. */
export function formatMetricsThd(raw: unknown): string {
  return isRecord(raw) ? formatThd(raw) : UNAVAILABLE
}

/** Model names used by the no-API-key fallback path. */
export function isMockModel(model: unknown): boolean {
  if (typeof model !== 'string') return false
  return model.trim().toLowerCase() === 'mock-local'
}

export function resultTypeLabel(model: unknown): string {
  return isMockModel(model) ? '占位结果（未调用真实模型）' : '真实模型输出'
}

/** Format an ISO timestamp for display; falls back to the raw string. */
export function formatDateTime(value: unknown): string {
  if (value === null || value === undefined) return '未知时间'
  const text = String(value).trim()
  if (!text) return '未知时间'
  const parsed = new Date(text)
  if (Number.isNaN(parsed.getTime())) return text
  const pad = (part: number): string => String(part).padStart(2, '0')
  return (
    `${parsed.getFullYear()}-${pad(parsed.getMonth() + 1)}-${pad(parsed.getDate())} ` +
    `${pad(parsed.getHours())}:${pad(parsed.getMinutes())}:${pad(parsed.getSeconds())}`
  )
}

export interface MappingRow {
  label: string
  value: string
}

function formatScale(value: unknown): string {
  const number = toFiniteNumber(value)
  if (number === null) return UNAVAILABLE
  if (Number.isInteger(number)) return String(number)
  return String(Number(number.toPrecision(6)))
}

/** Render a persisted column mapping as display rows (legacy-safe). */
export function describeMapping(raw: unknown): MappingRow[] | null {
  if (!isRecord(raw) || Object.keys(raw).length === 0) return null
  const rows: MappingRow[] = [
    { label: '时间列', value: typeof raw.time_col === 'string' && raw.time_col ? raw.time_col : UNAVAILABLE },
    { label: '时间倍率（→ 秒）', value: `×${formatScale(raw.time_scale)}` },
    { label: 'CH1 列', value: typeof raw.ch1_col === 'string' && raw.ch1_col ? raw.ch1_col : UNAVAILABLE },
    { label: 'CH1 倍率（→ 伏特）', value: `×${formatScale(raw.ch1_scale)}` },
  ]
  if (typeof raw.ch2_col === 'string' && raw.ch2_col) {
    rows.push({ label: 'CH2 列', value: raw.ch2_col })
    rows.push({ label: 'CH2 倍率（→ 伏特）', value: `×${formatScale(raw.ch2_scale)}` })
  } else {
    rows.push({ label: 'CH2 列', value: '未使用' })
  }
  return rows
}

/** Summarize live metrics into the format used by the diagnosis panel. */
export function formatLiveMetricsSummary(metrics: MetricsResult): string {
  const frequency =
    metrics.freq_fundamental == null ? UNAVAILABLE : `${metrics.freq_fundamental.toFixed(2)} Hz`
  const thd =
    metrics.thd_percent == null ? UNAVAILABLE : `${metrics.thd_percent.toFixed(3)}%`
  return `基频 ${frequency} · Vpp ${metrics.vpp.toFixed(4)} V · THD ${thd}`
}

export function truncateText(value: unknown, maxLength: number): string {
  if (value === null || value === undefined) return ''
  const text = String(value).replace(/\s+/g, ' ').trim()
  return text.length > maxLength ? `${text.slice(0, maxLength)}…` : text
}
