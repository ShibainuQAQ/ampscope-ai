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
          @click="exportReport"
        >
          {{ downloading ? '导出中…' : '下载 Markdown 报告' }}
        </button>
      </div>
    </div>

    <p v-if="copyTip" class="tip-line" role="status">{{ copyTip }}</p>

    <div v-if="loading" class="state-box">
      <p class="muted-tip">正在生成报告…</p>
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
      <p class="report-source">
        本报告由后端 <code>/api/report</code> 依据诊断记录 #{{ recordId }}
        生成，包含文件名、列映射、实测指标与诊断结论；下载文件与下方预览内容一致。
      </p>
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
          @click="exportReport"
        >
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
  color: #64748b;
  display: flex;
  gap: 0.35rem;
}
.inline-link {
  color: #38bdf8;
  text-decoration: none;
}
.report-sub {
  margin: 0;
  font-size: 0.78rem;
  color: #94a3b8;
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
  color: #bae6fd;
  background: #082f49;
  border: 1px solid #0c4a6e;
  border-radius: 6px;
}
.state-box {
  padding: 1.5rem 0.75rem;
  text-align: center;
  border-radius: 8px;
}
.state-title {
  margin: 0 0 0.35rem;
  font-size: 0.95rem;
  color: #e2e8f0;
}
.state-actions {
  display: flex;
  gap: 0.5rem;
  justify-content: center;
  margin-top: 0.6rem;
}
.not-found-box {
  background: #0f172a;
  border: 1px dashed #a16207;
}
.not-found-box .state-title {
  color: #fbbf24;
}
.error-box {
  background: #1c0a0a;
  border: 1px dashed #7f1d1d;
  color: #fca5a5;
}
.report-source {
  margin: 0 0 0.7rem;
  font-size: 0.76rem;
  color: #64748b;
}
.report-source code {
  background: #0f172a;
  border: 1px solid #1e293b;
  border-radius: 4px;
  padding: 0 0.25rem;
}
.report-paper {
  background: #0b1220;
  border: 1px solid #1e293b;
  border-radius: 8px;
  padding: 1rem 1.15rem;
}
.report-actions {
  display: flex;
  gap: 0.5rem;
  justify-content: flex-end;
  margin-top: 0.85rem;
}
</style>
