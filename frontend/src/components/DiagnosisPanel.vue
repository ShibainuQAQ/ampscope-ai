<script setup lang="ts">
import { ref } from 'vue'
import { RouterLink } from 'vue-router'
import { downloadReport, saveBlobToDisk } from '../api/client'
import { extractErrorMessage } from '../api/errors'
import { useSessionStore } from '../stores/session'
import { kimiStatus, openKimiSettings } from '../utils/kimiSettings'
import { formatDateTime, formatLiveMetricsSummary } from '../utils/metrics'
import MarkdownBlock from './MarkdownBlock.vue'

const store = useSessionStore()
const downloading = ref(false)
const reportError = ref<string | null>(null)

async function exportReport() {
  const recordId = store.diagnosis?.history_id
  if (!recordId || downloading.value) return
  downloading.value = true
  reportError.value = null
  try {
    const { blob, filename } = await downloadReport(recordId)
    saveBlobToDisk(blob, filename)
  } catch (err: unknown) {
    reportError.value = extractErrorMessage(err, '报告下载失败')
  } finally {
    downloading.value = false
  }
}

function retryDiagnosis() {
  void store.triggerDiagnosis()
}
</script>

<template>
  <section class="panel-card">
    <div class="panel-head">
      <h2 class="panel-title">事实锚定 AI 故障归因</h2>
      <span v-if="store.diagnosis" class="type-badge" :class="{ mock: store.diagnosis.is_mock }">
        {{ store.diagnosis.is_mock ? '占位结果' : '真实模型' }}
      </span>
    </div>

    <p v-if="kimiStatus?.source === 'none'" class="availability-tip">
      当前为占位诊断。<button type="button" class="btn-secondary" @click="openKimiSettings">配置 Kimi</button>
    </p>

    <label class="context-label">
      <span>电路背景补充（可选，如拓扑、电源电压、异常现象）</span>
      <textarea
        v-model="store.circuitContext"
        rows="3"
        maxlength="2000"
        placeholder="例如：共射放大电路，Vcc = 12V，输入 1kHz 100mV 正弦波，输出疑似顶部削波..."
      />
    </label>

    <p v-if="store.metricsLoading" class="availability-tip">实测指标计算中，请稍候…</p>
    <p v-else-if="!store.metrics" class="availability-tip">
      请先完成列映射并得到实测指标，再发起 AI 诊断。
    </p>
    <p v-else class="availability-tip ready">
      当前实测：{{ formatLiveMetricsSummary(store.metrics) }}
      <span v-if="store.selection?.t_start != null && store.selection?.t_end != null">
        （选区指标）
      </span>
    </p>

    <button
      type="button"
      class="btn-primary diagnose-btn"
      :disabled="!store.canDiagnose"
      @click="retryDiagnosis"
    >
      {{
        store.diagnosing
          ? '诊断推理中…'
          : store.diagnosis
            ? '按当前上下文重新诊断'
            : '基于实测指标发起 AI 诊断'
      }}
    </button>

    <div v-if="store.diagnosisError" class="diag-error" role="alert">
      <span>{{ store.diagnosisError }}</span>
      <button
        type="button"
        class="btn-secondary"
        :disabled="store.diagnosing || !store.metrics"
        @click="retryDiagnosis"
      >
        重试
      </button>
    </div>

    <div v-if="store.diagnosis" class="diagnosis-result">
      <div v-if="store.diagnosisIsStale" class="stale-banner" role="status">
        <strong>该结论属于旧上下文</strong>
        <span>结果归属：{{ store.diagnosisContextLabel }}</span>
        <span>当前文件 / 映射 / 选区已变化，引用前请按当前上下文重新诊断。</span>
      </div>

      <div class="diag-meta">
        <span>模型：{{ store.diagnosis.model || '未知模型' }}</span>
        <span v-if="store.diagnosis.is_mock" class="mock-badge">占位模式（未调用真实模型）</span>
        <span v-if="store.diagnosis.history_id">
          记录
          <RouterLink class="record-link" :to="`/history/${store.diagnosis.history_id}`">
            #{{ store.diagnosis.history_id }}
          </RouterLink>
        </span>
        <span v-else class="muted-inline">未写入历史库</span>
        <span v-if="store.diagnosisReceivedAt">
          生成于 {{ formatDateTime(store.diagnosisReceivedAt) }}
        </span>
      </div>

      <p class="context-tag">结果归属：{{ store.diagnosisContextLabel }}</p>

      <MarkdownBlock :source="store.diagnosis.summary" empty-text="模型未返回有效诊断内容。" />

      <div class="diag-actions">
        <RouterLink
          v-if="store.diagnosis.history_id"
          class="btn-secondary link-btn"
          :to="`/history/${store.diagnosis.history_id}`"
        >
          查看历史详情
        </RouterLink>
        <RouterLink
          v-if="store.diagnosis.history_id"
          class="btn-secondary link-btn"
          :to="`/report/${store.diagnosis.history_id}`"
        >
          报告预览
        </RouterLink>
        <button
          v-if="store.diagnosis.history_id"
          type="button"
          class="btn-primary"
          :disabled="downloading"
          @click="exportReport"
        >
          {{ downloading ? '导出中…' : '导出 Markdown 报告' }}
        </button>
      </div>

      <p v-if="reportError" class="report-error" role="alert">{{ reportError }}</p>
    </div>
  </section>
</template>

<style scoped>
.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}
.panel-head .panel-title {
  margin-bottom: 0.75rem;
}
.type-badge {
  font-size: 0.72rem;
  color: #38bdf8;
  background: #082f49;
  border: 1px solid #0c4a6e;
  border-radius: 4px;
  padding: 0.1rem 0.4rem;
  margin-bottom: 0.75rem;
  white-space: nowrap;
}
.type-badge.mock {
  color: #fde68a;
  background: #78350f;
  border-color: #92400e;
}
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
.availability-tip {
  margin: 0 0 0.65rem;
  font-size: 0.78rem;
  color: #94a3b8;
}
.availability-tip.ready {
  color: #38bdf8;
}
.diagnose-btn {
  width: 100%;
}
.diag-error {
  margin-top: 0.75rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.6rem;
  background: #450a0a;
  border: 1px solid #b91c1c;
  color: #fecaca;
  border-radius: 6px;
  padding: 0.55rem 0.7rem;
  font-size: 0.8rem;
}
.diagnosis-result {
  margin-top: 0.85rem;
  background: #0f172a;
  border: 1px solid #334155;
  border-radius: 6px;
  padding: 0.75rem;
}
.stale-banner {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  margin: -0.15rem 0 0.65rem;
  background: #422006;
  border: 1px solid #a16207;
  color: #fde68a;
  border-radius: 6px;
  padding: 0.5rem 0.65rem;
  font-size: 0.76rem;
  line-height: 1.45;
}
.diag-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
  font-size: 0.75rem;
  color: #94a3b8;
  margin-bottom: 0.35rem;
}
.muted-inline {
  color: #64748b;
}
.record-link {
  color: #38bdf8;
}
.mock-badge {
  background: #78350f;
  color: #fde68a;
  padding: 0 0.4rem;
  border-radius: 4px;
}
.context-tag {
  margin: 0 0 0.55rem;
  font-size: 0.74rem;
  color: #64748b;
  word-break: break-word;
}
.diag-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-top: 0.85rem;
  align-items: center;
}
.link-btn {
  text-decoration: none;
  display: inline-flex;
  align-items: center;
}
.report-error {
  margin: 0.55rem 0 0;
  font-size: 0.78rem;
  color: #fca5a5;
}
</style>
