<script setup lang="ts">
import { useSessionStore } from '../stores/session'

const store = useSessionStore()
</script>

<template>
  <section class="panel-card">
    <h2 class="panel-title">事实锚定 AI 故障归因</h2>
    <label class="context-label">
      <span>电路背景补充（可选，如拓扑、电源电压、异常现象）</span>
      <textarea
        v-model="store.circuitContext"
        rows="3"
        placeholder="例如：共射放大电路，Vcc = 12V，输入 1kHz 100mV 正弦波，输出疑似顶部削波..."
      />
    </label>

    <button
      type="button"
      class="btn-primary"
      :disabled="!store.metrics || store.diagnosing"
      @click="store.triggerDiagnosis()"
    >
      {{ store.diagnosing ? '诊断推理中...' : '基于实测指标发起 AI 诊断' }}
    </button>

    <div v-if="store.diagnosis" class="diagnosis-result">
      <div class="diag-meta">
        <span>模型：{{ store.diagnosis.model }}</span>
        <span v-if="store.diagnosis.is_mock" class="mock-badge">占位模式</span>
        <span v-if="store.diagnosis.history_id">记录 #{{ store.diagnosis.history_id }}</span>
      </div>
      <pre class="diag-text">{{ store.diagnosis.summary }}</pre>
    </div>
  </section>
</template>

<style scoped>
.context-label {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  font-size: 0.82rem;
  margin-bottom: 0.75rem;
}
.context-label textarea {
  background: #0f172a;
  color: #f8fafc;
  border: 1px solid #334155;
  border-radius: 6px;
  padding: 0.5rem;
  resize: vertical;
  font-family: inherit;
}
.diagnosis-result {
  margin-top: 0.85rem;
  background: #0f172a;
  border: 1px solid #334155;
  border-radius: 6px;
  padding: 0.75rem;
}
.diag-meta {
  display: flex;
  gap: 0.6rem;
  font-size: 0.75rem;
  color: #94a3b8;
  margin-bottom: 0.5rem;
}
.mock-badge {
  background: #78350f;
  color: #fde68a;
  padding: 0 0.4rem;
  border-radius: 4px;
}
.diag-text {
  white-space: pre-wrap;
  word-break: break-word;
  margin: 0;
  font-size: 0.85rem;
  line-height: 1.5;
  font-family: inherit;
}
</style>
