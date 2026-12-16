<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useSessionStore } from '../stores/session'
import { validateMapping } from '../utils/mapping'
import { TIME_UNITS, VOLT_UNITS, type UnitPreset } from '../utils/units'

const store = useSessionStore()

const customTimeMode = ref(false)
const customCh1Mode = ref(false)
const customCh2Mode = ref(false)

function isPresetValue(val: number, presets: UnitPreset[]): boolean {
  return presets.some((p) => p.value === val)
}

watch(
  () => store.fileId,
  () => {
    customTimeMode.value = !isPresetValue(store.draftMapping.time_scale, TIME_UNITS)
    customCh1Mode.value = !isPresetValue(store.draftMapping.ch1_scale, VOLT_UNITS)
    customCh2Mode.value = !isPresetValue(store.draftMapping.ch2_scale, VOLT_UNITS)
  },
)

const timePresetValue = computed(() =>
  customTimeMode.value || !isPresetValue(store.draftMapping.time_scale, TIME_UNITS)
    ? 'custom'
    : String(store.draftMapping.time_scale),
)

const ch1PresetValue = computed(() =>
  customCh1Mode.value || !isPresetValue(store.draftMapping.ch1_scale, VOLT_UNITS)
    ? 'custom'
    : String(store.draftMapping.ch1_scale),
)

const ch2PresetValue = computed(() =>
  customCh2Mode.value || !isPresetValue(store.draftMapping.ch2_scale, VOLT_UNITS)
    ? 'custom'
    : String(store.draftMapping.ch2_scale),
)

function handlePresetChange(kind: 'time' | 'ch1' | 'ch2', event: Event) {
  const value = (event.target as HTMLSelectElement).value
  if (value === 'custom') {
    if (kind === 'time') customTimeMode.value = true
    if (kind === 'ch1') customCh1Mode.value = true
    if (kind === 'ch2') customCh2Mode.value = true
    return
  }
  const num = Number(value)
  if (kind === 'time') {
    customTimeMode.value = false
    store.draftMapping.time_scale = num
  } else if (kind === 'ch1') {
    customCh1Mode.value = false
    store.draftMapping.ch1_scale = num
  } else {
    customCh2Mode.value = false
    store.draftMapping.ch2_scale = num
  }
}

function formatPreviewConversion(col: string | null | undefined, scale: number, unit: string): string {
  if (!col || store.previewRows.length === 0) {
    return ''
  }
  const raw = store.previewRows[0]?.[col]
  if (raw === null || raw === undefined || raw === '') {
    return '首行为空值'
  }
  const num = Number(raw)
  if (!Number.isFinite(num)) {
    return `首行 "${String(raw)}" 非有效数值`
  }
  if (!Number.isFinite(scale) || scale <= 0) {
    return `首行 ${raw}（倍率无效）`
  }
  const converted = num * scale
  const formatted =
    Math.abs(converted) > 0 && Math.abs(converted) < 1e-4
      ? converted.toExponential(3)
      : Number(converted.toPrecision(5)).toString()
  return `首行 ${raw} → ${formatted} ${unit}`
}

const validationErrors = computed(() => {
  if (store.columns.length === 0) {
    return []
  }
  return validateMapping(store.draftMapping, store.columns)
})

const isDirty = computed(() => {
  if (!store.mappingApplied) {
    return false
  }
  const a = store.draftMapping
  const b = store.mapping
  return (
    a.time_col !== b.time_col ||
    a.ch1_col !== b.ch1_col ||
    (a.ch2_col ?? null) !== (b.ch2_col ?? null) ||
    a.time_scale !== b.time_scale ||
    a.ch1_scale !== b.ch1_scale ||
    a.ch2_scale !== b.ch2_scale
  )
})

const isApplying = computed(() => store.waveformLoading || store.metricsLoading)

function applyMapping() {
  void store.applyMapping()
}
</script>

<template>
  <section class="panel-card">
    <h2 class="panel-title"><span class="panel-index">03</span>通道映射</h2>
    <div v-if="store.columns.length === 0" class="muted-tip">
      请先上传 CSV 文件以读取列名。
    </div>
    <form v-else class="mapper-form" @submit.prevent="applyMapping">
      <label class="field">
        <span>时间列 (Time)</span>
        <select v-model="store.draftMapping.time_col">
          <option v-for="col in store.columns" :key="col" :value="col">{{ col }}</option>
        </select>
      </label>

      <div class="field">
        <label class="field-label" for="time-unit-select">时间单位 / 倍率</label>
        <select
          id="time-unit-select"
          :value="timePresetValue"
          @change="handlePresetChange('time', $event)"
        >
          <option v-for="u in TIME_UNITS" :key="u.unit" :value="String(u.value)">
            {{ u.label }}
          </option>
          <option value="custom">自定义倍率</option>
        </select>
        <input
          v-if="timePresetValue === 'custom'"
          v-model.number="store.draftMapping.time_scale"
          type="number"
          step="any"
          min="1e-12"
          placeholder="输入时间倍率"
        />
        <span class="scale-hint">
          原始值 × 倍率 = 秒
          <template v-if="formatPreviewConversion(store.draftMapping.time_col, store.draftMapping.time_scale, 's')">
            · {{ formatPreviewConversion(store.draftMapping.time_col, store.draftMapping.time_scale, 's') }}
          </template>
        </span>
      </div>

      <label class="field">
        <span>CH1 列（主通道）</span>
        <select v-model="store.draftMapping.ch1_col">
          <option value="" disabled>请选择 CH1 列</option>
          <option v-for="col in store.columns" :key="col" :value="col">{{ col }}</option>
        </select>
      </label>

      <div class="field">
        <label class="field-label" for="ch1-unit-select">CH1 单位 / 倍率</label>
        <select
          id="ch1-unit-select"
          :value="ch1PresetValue"
          @change="handlePresetChange('ch1', $event)"
        >
          <option v-for="u in VOLT_UNITS" :key="u.unit" :value="String(u.value)">
            {{ u.label }}
          </option>
          <option value="custom">自定义倍率</option>
        </select>
        <input
          v-if="ch1PresetValue === 'custom'"
          v-model.number="store.draftMapping.ch1_scale"
          type="number"
          step="any"
          min="1e-12"
          placeholder="输入 CH1 倍率"
        />
        <span class="scale-hint">
          原始值 × 倍率 = 伏
          <template v-if="formatPreviewConversion(store.draftMapping.ch1_col, store.draftMapping.ch1_scale, 'V')">
            · {{ formatPreviewConversion(store.draftMapping.ch1_col, store.draftMapping.ch1_scale, 'V') }}
          </template>
        </span>
      </div>

      <label class="field">
        <span>CH2 列（可选）</span>
        <select v-model="store.draftMapping.ch2_col">
          <option :value="null">无 (单通道)</option>
          <option v-for="col in store.columns" :key="col" :value="col">{{ col }}</option>
        </select>
      </label>

      <div v-if="store.draftMapping.ch2_col" class="field">
        <label class="field-label" for="ch2-unit-select">CH2 单位 / 倍率</label>
        <select
          id="ch2-unit-select"
          :value="ch2PresetValue"
          @change="handlePresetChange('ch2', $event)"
        >
          <option v-for="u in VOLT_UNITS" :key="u.unit" :value="String(u.value)">
            {{ u.label }}
          </option>
          <option value="custom">自定义倍率</option>
        </select>
        <input
          v-if="ch2PresetValue === 'custom'"
          v-model.number="store.draftMapping.ch2_scale"
          type="number"
          step="any"
          min="1e-12"
          placeholder="输入 CH2 倍率"
        />
        <span class="scale-hint">
          原始值 × 倍率 = 伏
          <template v-if="formatPreviewConversion(store.draftMapping.ch2_col, store.draftMapping.ch2_scale, 'V')">
            · {{ formatPreviewConversion(store.draftMapping.ch2_col, store.draftMapping.ch2_scale, 'V') }}
          </template>
        </span>
      </div>

      <ul v-if="validationErrors.length > 0" class="validation-list" role="alert">
        <li v-for="err in validationErrors" :key="err">{{ err }}</li>
      </ul>

      <p v-if="isDirty" class="dirty-tip">
        映射已修改，点击应用后生效（将清除当前选区与指标）
      </p>

      <div v-if="store.analysisError" class="alert-error" role="alert">
        {{ store.analysisError }}
      </div>

      <button
        type="submit"
        class="btn-primary apply-btn"
        :disabled="validationErrors.length > 0 || isApplying"
        :aria-busy="isApplying"
      >
        <span v-if="isApplying" class="btn-spinner" aria-hidden="true" />
        <span>{{ isApplying ? '加载与计算中...' : '应用映射并渲染波形' }}</span>
      </button>
    </form>
  </section>
</template>

<style scoped>
.mapper-form {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}
.apply-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.apply-btn span:last-child {
  position: relative;
  z-index: 1;
}
.field {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  font-size: 0.85rem;
  animation: rise-in 0.3s var(--as-ease-out) both;
}
.mapper-form > .field:nth-of-type(1) { animation-delay: 40ms; }
.mapper-form > .field:nth-of-type(2) { animation-delay: 85ms; }
.mapper-form > .field:nth-of-type(3) { animation-delay: 130ms; }
.mapper-form > .field:nth-of-type(4) { animation-delay: 175ms; }
.mapper-form > .field:nth-of-type(5) { animation-delay: 220ms; }
.field-label {
  font-size: 0.85rem;
}
.field select,
.field input {
  background: var(--as-input-bg);
  color: var(--as-text);
  border: 1px solid var(--as-border-strong);
  border-radius: 9px;
  padding: 0.42rem 0.5rem;
  transition: border-color 0.25s ease, box-shadow 0.25s ease;
}
.field select:hover,
.field input:hover {
  border-color: color-mix(in srgb, var(--as-accent-soft) 32%, var(--as-border-strong));
}
.scale-hint {
  font-size: 0.74rem;
  color: var(--as-muted);
  line-height: 1.35;
}
.validation-list {
  margin: 0;
  padding: 0.5rem 0.7rem 0.5rem 1.3rem;
  background: #7f1d1d;
  border: 1px solid #ef4444;
  border-radius: 8px;
  color: #fecaca;
  font-size: 0.78rem;
  line-height: 1.45;
  animation: shake-in 0.2s ease both;
}
.dirty-tip {
  margin: 0;
  font-size: 0.76rem;
  color: #fbbf24;
  animation: fade-in-soft 0.2s ease both;
}
.alert-error {
  background: #7f1d1d;
  border: 1px solid #ef4444;
  color: #fecaca;
  border-radius: 8px;
  padding: 0.45rem 0.65rem;
  font-size: 0.8rem;
  line-height: 1.4;
  animation: shake-in 0.2s ease both;
}
</style>
