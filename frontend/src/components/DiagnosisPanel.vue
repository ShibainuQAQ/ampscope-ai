<script setup lang="ts">
import { ref } from 'vue'
import { RouterLink } from 'vue-router'
import { downloadReport, saveBlobToDisk } from '../api/client'
import { extractErrorMessage } from '../api/errors'
import { useSessionStore } from '../stores/session'
import { aiStatus, openAiSettings } from '../utils/aiSettings'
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
      <h2 class="panel-title">AI 辅助诊断</h2>
      <span v-if="store.diagnosis" class="type-badge" :class="{ mock: store.diagnosis.is_mock }">
        {{ store.diagnosis.is_mock ? '本地模拟' : 'AI 模型' }}
      </span>
    </div>

    <p v-if="aiStatus?.source === 'none'" class="availability-tip model-tip">
      还没配置 AI 模型，可以先用本地模拟结果体验诊断。
      <button type="button" class="btn-secondary" @click="openAiSettings">去配置</button>
    </p>

    <div class="diag-toolbar">
      <label class="context-label">
        <span>补充一点电路情况（可选）</span>
        <textarea
          v-model="store.circuitContext"
          rows="2"
          maxlength="2000"
          placeholder="比如：共射放大电路，Vcc = 12V，输入 1kHz 100mV 正弦波，感觉顶部有点削平…"
        />
      </label>

      <div class="diag-trigger">
        <p v-if="store.metricsLoading" class="availability-tip">正在计算实测指标…</p>
        <p v-else-if="!store.metrics" class="availability-tip">
          导入波形并算出指标后，就能开始诊断了。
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
          :aria-busy="store.diagnosing"
          :disabled="!store.canDiagnose"
          @click="retryDiagnosis"
        >
          <span v-if="store.diagnosing" class="btn-spinner" aria-hidden="true" />
          <span class="diagnose-label">
            {{
              store.diagnosing
                ? '正在分析指标…'
                : store.diagnosis
                  ? '重新诊断'
                  : '开始 AI 诊断'
            }}
          </span>
        </button>
      </div>
    </div>

    <div v-if="store.diagnosing" class="diagnosis-pending" role="status" aria-live="polite">
      <div class="pending-head">
        <span class="pending-orbit" aria-hidden="true" />
        <div class="pending-copy">
          <strong>正在对照实测指标分析原因…</strong>
          <span>分析只引用当前算出的数值，不会凭空编造未测参数。</span>
        </div>
      </div>
      <div class="pending-lines" aria-hidden="true">
        <span class="skeleton skeleton-line" style="width: 92%" />
        <span class="skeleton skeleton-line" style="width: 74%" />
        <span class="skeleton skeleton-line" style="width: 58%" />
      </div>
    </div>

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

    <div v-if="store.diagnosis" class="diagnosis-result" aria-live="polite">
      <div v-if="store.diagnosisIsStale" class="stale-banner" role="status">
        <span>波形或选区刚调整过，下面还是上一次的分析结论，需要的话点「重新诊断」更新。</span>
        <span>结果归属：{{ store.diagnosisContextLabel }}</span>
      </div>

      <div class="diag-meta-bar">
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
      </div>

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
          class="btn-secondary"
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
  font-size: 0.7rem;
  color: var(--as-text-sec);
  background: var(--as-sub-bg);
  border: 1px solid var(--as-border-strong);
  border-radius: 999px;
  padding: 2px 9px;
  margin-bottom: 0.75rem;
  white-space: nowrap;
}
.type-badge.mock {
  color: var(--as-warn-text);
  background: var(--as-warn-bg);
  border-color: var(--as-warn-border);
}
.diag-toolbar {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(250px, 320px);
  gap: 0.9rem 1.25rem;
  align-items: end;
}
.diag-trigger {
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
  min-width: 0;
}
.context-label {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  font-size: 0.82rem;
  margin-bottom: 0;
}
.context-label textarea {
  background: var(--as-input-bg);
  color: var(--as-text);
  border: 1px solid var(--as-border-strong);
  border-radius: 8px;
  padding: 0.5rem 0.65rem;
  resize: vertical;
  min-height: 60px;
  font-family: inherit;
  transition: border-color 0.18s ease, box-shadow 0.18s ease;
}
.context-label textarea:focus {
  border-color: color-mix(in srgb, var(--as-accent) 50%, var(--as-border-strong));
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--as-accent) 10%, transparent);
  outline: none;
}
.availability-tip {
  margin: 0;
  font-size: 0.78rem;
  line-height: 1.45;
  color: var(--as-muted);
}
.availability-tip.model-tip {
  margin-bottom: 12px;
  padding: 8px 12px;
  background: var(--as-accent-faint);
  border: 1px solid var(--as-border);
  border-radius: var(--as-radius-sm);
  color: var(--as-text-sec);
}
.availability-tip.ready {
  color: var(--as-accent-soft);
}
.availability-tip .btn-secondary {
  margin-left: 0.5rem;
  padding: 0.15rem 0.55rem;
  font-size: 0.74rem;
}
.diagnose-btn {
  width: 100%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.diagnose-btn .diagnose-label,
.diagnose-btn .btn-spinner {
  position: relative;
  z-index: 1;
}
.diag-error {
  margin-top: 0.75rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.6rem;
  padding: 0.55rem 0.7rem;
  font-size: 0.8rem;
}
.diagnosis-pending {
  position: relative;
  margin-top: 0.85rem;
  padding: 0.8rem;
  border: 1px solid var(--as-border);
  border-radius: var(--as-radius-sm);
  background: var(--as-sub-bg);
  animation: fade-in-soft 0.2s ease both;
}
.pending-head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 0.65rem;
}
.pending-orbit {
  flex: none;
  width: 15px;
  height: 15px;
  border: 2px solid color-mix(in srgb, var(--as-muted) 35%, transparent);
  border-top-color: var(--as-accent-soft);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}
.pending-copy {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}
.pending-copy strong {
  font-size: 0.82rem;
  font-weight: 500;
  color: var(--as-text-sec);
}
.pending-copy span {
  font-size: 0.76rem;
  color: var(--as-muted);
}
.pending-lines {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.diagnosis-result {
  margin-top: 1rem;
  padding: 1.05rem 1.25rem;
  border-radius: 8px;
  background: var(--as-sub-bg);
  border: 1px solid var(--as-border);
  animation: rise-in 0.24s var(--as-ease-out) both;
}
.diagnosis-result :deep(.markdown-body) {
  font-size: 0.9rem;
  line-height: 1.72;
}
.diagnosis-result :deep(.markdown-body h1),
.diagnosis-result :deep(.markdown-body h2),
.diagnosis-result :deep(.markdown-body h3) {
  padding-top: 0.45rem;
  border-top: 1px dashed color-mix(in srgb, var(--as-border) 75%, transparent);
}
.diagnosis-result :deep(.markdown-body > :first-child) {
  margin-top: 0;
  padding-top: 0;
  border-top: 0;
}
.stale-banner {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  margin: -0.15rem 0 0.75rem;
  border: 1px solid var(--as-warn-border);
  border-radius: var(--as-radius-sm);
  padding: 0.55rem 0.75rem;
  font-size: 0.78rem;
  line-height: 1.45;
}
.diag-meta-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.4rem 1rem;
  margin-bottom: 0.75rem;
  padding-bottom: 0.65rem;
  border-bottom: 1px solid var(--as-border);
}
.diag-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.65rem;
  font-size: 0.76rem;
  color: var(--as-muted);
}
.muted-inline {
  color: var(--as-muted);
  opacity: 0.8;
}
.record-link {
  color: var(--as-accent-soft);
  text-decoration: none;
  border-bottom: 1px dashed color-mix(in srgb, var(--as-accent-soft) 45%, transparent);
  transition: color 0.2s ease, border-color 0.2s ease;
}
.record-link:hover {
  color: var(--as-text);
  border-bottom-color: var(--as-text);
}
.mock-badge {
  background: var(--as-warn-bg);
  color: var(--as-warn-text);
  border: 1px solid var(--as-warn-border);
  padding: 1px 6px;
  border-radius: 999px;
}
.context-tag {
  margin: 0;
  font-size: 0.74rem;
  color: var(--as-muted);
  word-break: break-word;
}
@media (max-width: 820px) {
  .diag-toolbar {
    grid-template-columns: minmax(0, 1fr);
    align-items: stretch;
  }
  .diagnosis-result {
    padding: 0.85rem;
  }
}
.diag-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-top: 0.85rem;
  align-items: center;
  padding-top: 0.75rem;
  border-top: 1px solid var(--as-border);
}
.link-btn {
  text-decoration: none;
  display: inline-flex;
  align-items: center;
}
.report-error {
  margin: 0.55rem 0 0;
  font-size: 0.78rem;
  color: var(--as-danger-text);
}
</style>
