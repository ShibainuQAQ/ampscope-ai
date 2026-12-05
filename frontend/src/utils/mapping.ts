import type { ColumnMapping } from '../api/client'

export function validateMapping(m: ColumnMapping, columns: string[]): string[] {
  const errors: string[] = []

  if (columns.length < 2) {
    errors.push('CSV 至少需要时间列和一个通道列')
    return errors
  }

  if (!m.time_col || !columns.includes(m.time_col)) {
    errors.push('请选择有效的时间列')
  }

  if (!m.ch1_col || !columns.includes(m.ch1_col)) {
    errors.push('请选择有效的 CH1 主通道列')
  }

  if (m.time_col && m.ch1_col && m.time_col === m.ch1_col) {
    errors.push('时间列与 CH1 不能选择同一列')
  }

  if (m.ch2_col) {
    if (!columns.includes(m.ch2_col)) {
      errors.push('所选 CH2 列不存在于当前 CSV 中')
    } else if (m.ch2_col === m.time_col || m.ch2_col === m.ch1_col) {
      errors.push('CH2 不能与时间列或 CH1 相同')
    }
  }

  if (!Number.isFinite(m.time_scale) || m.time_scale <= 0) {
    errors.push('时间倍率必须为大于 0 的有限数值')
  }

  if (!Number.isFinite(m.ch1_scale) || m.ch1_scale <= 0) {
    errors.push('CH1 倍率必须为大于 0 的有限数值')
  }

  if (m.ch2_col && (!Number.isFinite(m.ch2_scale) || m.ch2_scale <= 0)) {
    errors.push('CH2 倍率必须为大于 0 的有限数值')
  }

  return errors
}
