<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { downloadReport, fetchHistoryDetail, saveBlobToDisk, type HistoryRecord } from '../api/client'
import { extractErrorMessage, isNotFoundError } from '../api/errors'
import MarkdownBlock from '../components/MarkdownBlock.vue'
import MetricsDetail from '../components/MetricsDetail.vue'
import {
  describeMapping,
  formatDateTime,
  isMockModel,
  normalizeMetrics,
  resultTypeLabel,
} from '../utils/metrics'

const route = useRoute()

const recordId = computed<number>(() => Number(route.params.id))
const record = ref<HistoryRecord | null>(null)
const loading = ref(false)
const errorMessage = ref<string | null>(null)
const notFound = ref(false)
const downloading = ref(false)
const downloadError = ref<string | null>(null)

const mappingRows = computed(() => describeMapping(record.value?.mapping))
const safeMetrics = computed(() =>
  record.value ? normalizeMetrics(record.value.metrics as unknown) : null,
)
const recordIsMock = computed(() => isMockModel(record.value?.model))

async function load() {
  const id = recordId.value
  if (!Number.isInteger(id) || id <= 0) {
    errorMessage.value = '无效的记录编号'
    notFound.value = true
    return
  }

  loading.value = true
  errorMessage.value = null
  notFound.value = false
  try {
    record.value = await fetchHistoryDetail(id)
  } catch (err: unknown) {
    record.value = null
    notFound.value = isNotFoundError(err)
    errorMessage.value = extractErrorMessage(err, '加载历史详情失败')
  } finally {
    loading.value = false
  }
}

watch(recordId, () => void load(), { immediate: true })

async function exportReport() {
  const id = recordId.value
  if (!Number.isInteger(id) || id <= 0 || downloading.value) return
  downloading.value = true
  downloadError.value = null
  try {
    const { blob, filename } = await downloadReport(id)
    saveBlobToDisk(blob, filename)
  } catch (err: unknown) {
    downloadError.value = extractErrorMessage(err, '报告下载失败')
  } finally {
    downloading.value = false
  }
}
</script>

<template>
  <section class="panel-card detail-shell">
    <div class="detail-head">
      <div>
        <p class="breadcrumb">
          <RouterLink to="/history" class="inline-link">诊断历史</RouterLink>
          <span>/</span>
          <span>记录 #{{ Number.isInteger(recordId) && recordId > 0 ? recordId : '?' }}</span>
        </p>
        <h2 class="panel-title">诊断记录</h2>
      </div>
      <div class="head-actions">
        <button type="button" class="btn-secondary" :disabled="loading" @click="load">
          重新加载
        </button>
        <RouterLink class="btn-secondary link-btn" to="/history">返回列表</RouterLink>
        <RouterLink
          v-if="record && !loading"
          class="btn-secondary link-btn"
          :to="`/report/${recordId}`"
        >
          报告预览
        </RouterLink>
        <button
          v-if="record && !loading"
          type="button"
          class="btn-primary"
          :disabled="downloading"
          @click="exportReport"
        >
          {{ downloading ? '导出中…' : '导出 Markdown 报告' }}
        </button>
      </div>
    </div>

    <p v-if="downloadError" class="error-inline" role="alert">{{ downloadError }}</p>

    <div v-if="loading" class="detail-skeleton" aria-busy="true" aria-label="正在加载记录">
      <div class="info-grid">
        <div v-for="n in 5" :key="n" class="info-item skeleton-card">
          <span class="skeleton skeleton-line" style="width: 42%" />
          <span class="skeleton skeleton-line" style="width: 66%; height: 14px" />
        </div>
      </div>
      <div v-for="n in 3" :key="n" class="skeleton-block">
        <span class="skeleton skeleton-line" style="width: 18%; height: 14px" />
        <span class="skeleton skeleton-line" style="width: 100%" />
        <span class="skeleton skeleton-line" style="width: 86%" />
      </div>
    </div>

    <div v-else-if="notFound" class="state-box not-found-box" role="alert">
      <p class="state-title">记录不存在</p>
      <p class="muted-tip">
        找不到编号为 #{{ recordId }} 的诊断记录，这条记录可能已被删除。
      </p>
      <RouterLink class="btn-secondary link-btn" to="/history">返回历史列表</RouterLink>
    </div>

    <div v-else-if="errorMessage" class="state-box error-box" role="alert">
      <p class="state-title">加载失败</p>
      <p>{{ errorMessage }}</p>
      <div class="state-actions">
        <button type="button" class="btn-secondary" @click="load">重试</button>
        <RouterLink class="btn-secondary link-btn" to="/history">返回列表</RouterLink>
      </div>
    </div>

    <template v-else-if="record">
      <div class="info-grid">
        <div class="info-item">
          <span class="label">记录编号</span>
          <strong>#{{ record.id }}</strong>
        </div>
        <div class="info-item">
          <span class="label">数据文件</span>
          <strong>{{ record.filename || '未命名文件' }}</strong>
        </div>
        <div class="info-item">
          <span class="label">创建时间</span>
          <strong :title="record.created_at">{{ formatDateTime(record.created_at) }}</strong>
        </div>
        <div class="info-item">
          <span class="label">诊断模型</span>
          <strong>
            {{ record.model || '未知模型' }}
            <span v-if="recordIsMock" class="mock-badge">占位结果</span>
          </strong>
        </div>
        <div class="info-item">
          <span class="label">结果类型</span>
          <strong>{{ resultTypeLabel(record.model) }}</strong>
        </div>
      </div>

      <section class="detail-section" style="--i: 0">
        <h3>列映射</h3>
        <p v-if="!mappingRows" class="muted-tip">该记录未保存列映射信息（可能由旧版本写入）。</p>
        <table v-else class="data-table">
          <tbody>
            <tr v-for="row in mappingRows" :key="row.label">
              <th>{{ row.label }}</th>
              <td>{{ row.value }}</td>
            </tr>
          </tbody>
        </table>
      </section>

      <section class="detail-section" style="--i: 1">
        <h3>实测物理指标</h3>
        <MetricsDetail :metrics="safeMetrics" />
      </section>

      <section class="detail-section" style="--i: 2">
        <h3>AI 故障归因结论</h3>
        <MarkdownBlock
          :source="record.diagnosis"
          empty-text="该记录未保存诊断结论。"
        />
      </section>

      <p class="limit-note">
        说明：历史库当前未保存选区范围与波形快照，因此本页与导出报告不含这两项；其余信息均真实取自记录
        #{{ record.id }}。
      </p>
    </template>
  </section>
</template>

<style scoped>
.detail-shell {
  max-width: 1100px;
  margin: 0 auto;
  animation: fade-in-soft 0.35s ease both;
}
.detail-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 1rem;
  margin-bottom: 0.85rem;
}
.breadcrumb {
  margin: 0 0 0.3rem;
  font-size: 0.78rem;
  color: var(--as-muted);
  display: flex;
  gap: 0.35rem;
}
.inline-link {
  color: var(--as-accent);
  text-decoration: none;
}
.head-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  justify-content: flex-end;
}
.link-btn {
  text-decoration: none;
  display: inline-flex;
  align-items: center;
}
.error-inline {
  margin: 0 0 0.75rem;
  padding: 0.5rem 0.7rem;
  font-size: 0.8rem;
  animation: shake-in 0.4s ease both;
}
.state-box .muted-tip { color: var(--as-text-sec); }
.state-box {
  padding: 1.6rem 0.75rem;
  text-align: center;
  border-radius: var(--as-radius-sm);
  animation: fade-in-soft 0.4s ease both;
}
.state-title {
  margin: 0 0 0.35rem;
  font-size: 0.95rem;
  color: var(--as-text-sec);
}
.state-actions {
  display: flex;
  gap: 0.5rem;
  justify-content: center;
  margin-top: 0.6rem;
}
.not-found-box {
  background: var(--as-warn-bg);
  border: 1px dashed var(--as-warn-border);
}
.not-found-box .state-title {
  color: var(--as-text);
  font-weight: 500;
}
.error-box {
  background: var(--as-danger-bg);
  border: 1px dashed var(--as-danger-border);
  color: var(--as-danger-text);
}
.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 0.55rem;
  margin-bottom: 0.85rem;
}
.info-item {
  background: var(--as-sub-bg);
  border: 1px solid var(--as-border);
  border-radius: 10px;
  padding: 0.55rem 0.65rem;
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}
.info-grid .info-item {
  animation: rise-in 0.3s var(--as-ease-out) both;
}
.info-grid .info-item:nth-child(1) { animation-delay: 40ms; }
.info-grid .info-item:nth-child(2) { animation-delay: 80ms; }
.info-grid .info-item:nth-child(3) { animation-delay: 120ms; }
.info-grid .info-item:nth-child(4) { animation-delay: 160ms; }
.info-grid .info-item:nth-child(5) { animation-delay: 200ms; }
.info-item .label {
  font-size: 0.74rem;
  color: var(--as-muted);
}
.info-item strong {
  font-size: 0.85rem;
  color: var(--as-text-sec);
  word-break: break-word;
}
.mock-badge {
  font-size: 0.7rem;
  color: var(--as-warn-text);
  background: var(--as-warn-bg);
  border: 1px solid var(--as-warn-border);
  border-radius: 999px;
  padding: 0 0.45rem;
  margin-left: 0.3rem;
}
.detail-section {
  margin-top: 0.9rem;
  padding-top: 0.8rem;
  border-top: 1px solid var(--as-border);
  animation: rise-in 0.3s var(--as-ease-out) both;
  animation-delay: calc(0.24s + var(--i, 0) * 80ms);
}
.detail-section h3 {
  margin: 0 0 0.55rem;
  font-size: 0.9rem;
  color: var(--as-text);
}
.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.8rem;
}
.data-table th,
.data-table td {
  border: 1px solid var(--as-border);
  padding: 0.35rem 0.5rem;
  text-align: left;
}
.data-table th {
  width: 220px;
  background: var(--as-input-bg);
  color: var(--as-muted);
  font-weight: 500;
}
.limit-note {
  margin: 0.9rem 0 0;
  padding-top: 0.7rem;
  border-top: 1px dashed var(--as-border);
  font-size: 0.76rem;
  color: var(--as-muted);
  line-height: 1.5;
}
.detail-skeleton {
  display: flex;
  flex-direction: column;
  gap: 0.8rem;
  padding-top: 0.2rem;
}
.detail-skeleton .info-item {
  gap: 0.5rem;
}
.skeleton-block {
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
  padding: 0.7rem;
  border: 1px solid var(--as-border);
  border-radius: 8px;
  background: var(--as-sub-bg);
}
</style>
