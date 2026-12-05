<script setup lang="ts">
import { useSessionStore } from '../stores/session'

const store = useSessionStore()

function applyMapping() {
  void store.loadWaveformAndMetrics()
}
</script>

<template>
  <section class="panel-card">
    <h2 class="panel-title">2. 列映射与单位缩放</h2>
    <div v-if="store.columns.length === 0" class="muted-tip">
      请先上传 CSV 文件以读取列名。
    </div>
    <form v-else class="mapper-form" @submit.prevent="applyMapping">
      <label class="field">
        <span>时间列 (Time)</span>
        <select v-model="store.mapping.time_col">
          <option v-for="col in store.columns" :key="col" :value="col">{{ col }}</option>
        </select>
      </label>

      <label class="field">
        <span>时间倍率 (换算为秒)</span>
        <input v-model.number="store.mapping.time_scale" type="number" step="any" min="1e-12" />
      </label>

      <label class="field">
        <span>CH1 列 (主通道 / 输出)</span>
        <select v-model="store.mapping.ch1_col">
          <option v-for="col in store.columns" :key="col" :value="col">{{ col }}</option>
        </select>
      </label>

      <label class="field">
        <span>CH1 倍率 (换算为 V)</span>
        <input v-model.number="store.mapping.ch1_scale" type="number" step="any" min="1e-12" />
      </label>

      <label class="field">
        <span>CH2 列 (可选 / 输入参考)</span>
        <select v-model="store.mapping.ch2_col">
          <option :value="null">无 (单通道)</option>
          <option v-for="col in store.columns" :key="col" :value="col">{{ col }}</option>
        </select>
      </label>

      <label v-if="store.mapping.ch2_col" class="field">
        <span>CH2 倍率 (换算为 V)</span>
        <input v-model.number="store.mapping.ch2_scale" type="number" step="any" min="1e-12" />
      </label>

      <button type="submit" class="btn-primary" :disabled="store.loading">
        渲染波形并计算指标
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
.field {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  font-size: 0.85rem;
}
.field select,
.field input {
  background: #0f172a;
  color: #f8fafc;
  border: 1px solid #334155;
  border-radius: 6px;
  padding: 0.4rem 0.5rem;
}
</style>
