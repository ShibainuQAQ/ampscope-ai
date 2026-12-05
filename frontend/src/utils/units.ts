export interface UnitPreset {
  value: number
  unit: string
  label: string
}

export const TIME_UNITS: UnitPreset[] = [
  { value: 1, unit: 's', label: '秒 (s · ×1)' },
  { value: 1e-3, unit: 'ms', label: '毫秒 (ms · ×1e-3)' },
  { value: 1e-6, unit: 'µs', label: '微秒 (µs · ×1e-6)' },
  { value: 1e-9, unit: 'ns', label: '纳秒 (ns · ×1e-9)' },
]

export const VOLT_UNITS: UnitPreset[] = [
  { value: 1, unit: 'V', label: '伏特 (V · ×1)' },
  { value: 1e-3, unit: 'mV', label: '毫伏 (mV · ×1e-3)' },
  { value: 1e-6, unit: 'µV', label: '微伏 (µV · ×1e-6)' },
]

export function guessScaleFromHeader(name: string, kind: 'time' | 'volt'): number | null {
  const normalized = name.trim().toLowerCase()
  if (!normalized) {
    return null
  }

  if (kind === 'time') {
    if (/(?:[([_\s]|^)ns(?:\)|\]|$)/i.test(normalized)) {
      return 1e-9
    }
    if (/(?:[([_\s]|^)(?:us|µs|μs)(?:\)|\]|$)/i.test(normalized)) {
      return 1e-6
    }
    if (/(?:[([_\s]|^)ms(?:\)|\]|$)/i.test(normalized)) {
      return 1e-3
    }
    if (/(?:[([_\s]|^)(?:s|sec|secs|second|seconds)(?:\)|\]|$)/i.test(normalized)) {
      return 1
    }
    return null
  }

  if (/(?:[([_\s]|^)(?:uv|µv|μv)(?:\)|\]|$)/i.test(normalized)) {
    return 1e-6
  }
  if (/(?:[([_\s]|^)mv(?:\)|\]|$)/i.test(normalized)) {
    return 1e-3
  }
  if (/(?:[([_\s]|^)(?:v|volt|volts)(?:\)|\]|$)/i.test(normalized)) {
    return 1
  }
  return null
}

export function guessTimeColumn(columns: string[]): number {
  const idx = columns.findIndex((col) =>
    /time|^t$|^t[\s_(\[]|时间|sec/i.test(col.trim()),
  )
  return idx >= 0 ? idx : 0
}

export function formatSeconds(t: number): string {
  if (!Number.isFinite(t)) {
    return '--'
  }
  const abs = Math.abs(t)
  if (abs === 0) {
    return '0.000 s'
  }
  if (abs >= 1) {
    return `${t.toFixed(3)} s`
  }
  if (abs >= 1e-3) {
    return `${(t * 1e3).toFixed(3)} ms`
  }
  if (abs >= 1e-6) {
    return `${(t * 1e6).toFixed(3)} µs`
  }
  return `${(t * 1e9).toFixed(3)} ns`
}
