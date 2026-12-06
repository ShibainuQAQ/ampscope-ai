<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import {
  downloadReport,
  fetchHistoryDetail,
  fetchReportMarkdown,
  saveBlobToDisk,
  type HistoryRecord,
} from '../api/client'
import { extractErrorMessage, isNotFoundError } from '../api/errors'
import MarkdownBlock from '../components/MarkdownBlock.vue'
import { formatDateTime } from '../utils/metrics'

const route = useRoute()

const recordId = computed<number>(() => Number(route.params.id))
const record = ref<HistoryRecord | null>(null)
const markdown = ref<string>('')
const loading = ref(false)
const errorMessage = ref<string | null>(null)
const notFound = ref(false)
const downloading = ref(false)
const copying = ref(false)
const copyTip = ref<string | null>(null)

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
  copyTip.value = null

  const [detailResult, reportResult] = await Promise.allSettled([
    fetchHistoryDetail(id),
    fetchReportMarkdown(id),
  ])

  if (reportResult.status === 'rejected') {
    markdown.value = ''
    record.value = null
    notFound.value = isNotFoundError(reportResult.reason)
    errorMessage.value = extractErrorMessage(reportResult.reason, '加载报告失败')
  } else {
    markdown.value = reportResult.value
    record.value = detailResult.status === 'fulfilled' ? detailResult.value : null
  }

  loading.value = false
}

watch(recordId, () => void load(), { immediate: true })

async function exportReport() {
  const id = recordId.value
  if (!Number.isInteger(id) || id <= 0 || downloading.value) return
  downloading.value = true
  copyTip.value = null
  try {
    const { blob, filename } = await downloadReport(id)
    saveBlobToDisk(blob, filename)
  } catch (err: unknown) {
    copyTip.value = extractErrorMessage(err, '报告下载失败')
  } finally {
    downloading.value = false
  }
}

async function copyMarkdown() {
  if (!markdown.value || copying.value) return
  copying.value = true
  copyTip.value = null
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(markdown.value)
      copyTip.value = '已复制 Markdown 到剪贴板。'
    } else {
      copyTip.value = '当前浏览器不支持剪贴板，请使用“下载 Markdown”。'
    }
  } catch {
    copyTip.value = '复制失败，请改用“下载 Markdown”。'
  } finally {
    copying.value = false
  }
}
</script>

<template>
  <section class="panel-card report-shell">
    <div class="report-head">
      <div>
        <p class="breadcrumb">
          <RouterLink to="/history" class="inline-link">诊断历史</RouterLink>
          <span>/</span>
          <span>报告 #{{ Number.isInteger(recordId) && recordId > 0 ? recordId : '?' }}</span>
        </p>
        <h2 class="panel-title">诊断报告预览与导出</h2>
        <p v-if="record" class="report-sub">
          {{ record.filename || '未命名文件' }} · {{ formatDateTime(record.created_at) }} ·
          {{ record.model || '未知模型' }}
        </p>
      </div>
      <div class="head-actions">
        <button type="button" class="btn-secondary" :disabled="loading" @click="load">
          重新加载
        </button>
        <RouterLink
          v-if="Number.isInteger(recordId) && recordId > 0"
          class="btn-secondary link-btn"
          :to="`/history/${recordId}`"
        >
          查看记录详情
        </RouterLink>
        <button
          type="button"
          class="btn-primary"
          :disabled="downloading || loading || !markdown"
          :aria-busy="downloading"
          @click="exportReport"
        >
          <span v-if="downloading" class="btn-spinner" aria-hidden="true" />
          {{ downloading ? '导出中…' : '下载 Markdown 报告' }}
        </button>
      </div>
    </div>

    <p v-if="copyTip" class="tip-line" role="status">{{ copyTip }}</p>

    <div v-if="loading" class="report-skeleton" aria-busy="true" aria-label="正在生成报告">
      <div class="skeleton skeleton-line" style="width: 34%; height: 18px" />
      <div class="skeleton skeleton-line" style="width: 100%" />
      <div class="skeleton skeleton-line" style="width: 92%" />
      <div class="skeleton skeleton-line" style="width: 68%" />
      <div class="skeleton skeleton-line" style="width: 100%; height: 160px" />
    </div>

    <div v-else-if="notFound" class="state-box not-found-box" role="alert">
      <p class="state-title">报告不存在</p>
      <p class="muted-tip">
        找不到编号为 #{{ recordId }} 的诊断记录，报告无法生成。记录可能已被删除。
      </p>
      <RouterLink class="btn-secondary link-btn" to="/history">返回历史列表</RouterLink>
    </div>

    <div v-else-if="errorMessage" class="state-box error-box" role="alert">
      <p class="state-title">报告生成失败</p>
      <p>{{ errorMessage }}</p>
      <div class="state-actions">
        <button type="button" class="btn-secondary" @click="load">重试</button>
        <RouterLink class="btn-secondary link-btn" to="/history">返回列表</RouterLink>
      </div>
    </div>

    <template v-else>
      <div class="report-paper">
        <MarkdownBlock :source="markdown" empty-text="该记录未生成报告内容。" />
      </div>
      <div class="report-actions">
        <button type="button" class="btn-secondary" :disabled="copying" @click="copyMarkdown">
          {{ copying ? '复制中…' : '复制 Markdown' }}
        </button>
        <button
          type="button"
          class="btn-primary"
          :disabled="downloading"
          :aria-busy="downloading"
          @click="exportReport"
        >
          <span v-if="downloading" class="btn-spinner" aria-hidden="true" />
          {{ downloading ? '导出中…' : '下载 Markdown 报告' }}
        </button>
      </div>
    </template>
  </section>
</template>

<style scoped>
.report-shell {
  max-width: 1100px;
  margin: 0 auto;
  animation: fade-in-soft 0.35s ease both;
}
.report-head {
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
  color: var(--as-accent-soft);
  text-decoration: none;
}
.report-sub {
  margin: 0;
  font-size: 0.78rem;
  color: var(--as-muted);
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
.tip-line {
  margin: 0 0 0.75rem;
  padding: 0.5rem 0.7rem;
  font-size: 0.8rem;
  color: var(--as-accent-soft);
  background: color-mix(in srgb, var(--as-accent) 10%, transparent);
  border: 1px solid var(--as-badge-border, var(--as-border));
  border-radius: 9px;
  animation: fade-in-soft 0.2s ease both;
}
.state-box {
  padding: 1.6rem 0.75rem;
  text-align: center;
  border-radius: 8px;
  animation: fade-in-soft 0.2s ease both;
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
  background: var(--as-sub-bg);
  border: 1px dashed #a16207;
}
.not-found-box .state-title {
  color: #fbbf24;
}
.error-box {
  background: rgba(38, 10, 10, 0.55);
  border: 1px dashed #7f1d1d;
  color: #fca5a5;
}
.report-paper {
  position: relative;
  background: var(--as-sub-bg);
  border: 1px solid var(--as-border);
  border-radius: 8px;
  padding: 1.1rem 1.25rem;
  animation: fade-in-soft 0.24s ease both;
}
.report-paper :deep(.markdown-body h1) {
  font-size: 1.3rem;
  letter-spacing: -0.015em;
}
.report-paper :deep(.markdown-body h2) {
  font-size: 1.04rem;
  padding-bottom: 0.3rem;
  border-bottom: 1px solid var(--as-border);
}
.report-paper :deep(.markdown-body h3) {
  font-size: 0.94rem;
  color: var(--as-text-sec);
}
.report-actions {
  display: flex;
  gap: 0.5rem;
  justify-content: flex-end;
  margin-top: 0.85rem;
  padding-top: 0.75rem;
  border-top: 1px dashed color-mix(in srgb, var(--as-border-strong) 70%, transparent);
}
.report-actions .btn-primary {
  display: inline-flex;
  align-items: center;
  gap: 7px;
}
.report-skeleton {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
  padding: 1rem;
  border: 1px solid var(--as-border);
  border-radius: 8px;
  background: var(--as-sub-bg);
}
.report-head .btn-primary {
  display: inline-flex;
  align-items: center;
  gap: 7px;
}
</style>
