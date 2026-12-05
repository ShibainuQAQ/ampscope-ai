<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { downloadReport, saveBlobToDisk } from '../api/client'
import { extractErrorMessage } from '../api/errors'
import { useSessionStore } from '../stores/session'
import {
  formatDateTime,
  formatMetricsThd,
  formatNumber,
  isMockModel,
  truncateText,
} from '../utils/metrics'

const store = useSessionStore()
const downloadingId = ref<number | null>(null)
const downloadError = ref<string | null>(null)

onMounted(() => {
  void store.loadHistory()
})

async function exportRecord(recordId: number) {
  if (downloadingId.value !== null) return
  downloadingId.value = recordId
  downloadError.value = null
  try {
    const { blob, filename } = await downloadReport(recordId)
    saveBlobToDisk(blob, filename)
  } catch (err: unknown) {
    downloadError.value = extractErrorMessage(err, '报告下载失败')
  } finally {
    downloadingId.value = null
  }
}
</script>

<template>
  <section class="panel-card">
    <div class="history-header">
      <div>
        <h2 class="panel-title">诊断历史记录</h2>
        <p class="history-sub">
          共 {{ store.historyList.length }} 条记录 · 点击条目查看详情，或直接导出 Markdown 报告
        </p>
      </div>
      <button
        type="button"
        class="btn-secondary"
        :disabled="store.loading"
        @click="store.loadHistory()"
      >
        {{ store.loading ? '加载中…' : '刷新列表' }}
      </button>
    </div>

    <div v-if="downloadError" class="error-banner" role="alert">
      {{ downloadError }}
      <button type="button" class="btn-secondary" @click="downloadError = null">关闭</button>
    </div>

    <div v-if="store.loading" class="state-box">
      <p class="muted-tip">正在加载历史记录…</p>
    </div>
    <div v-else-if="store.errorMessage" class="state-box error-box" role="alert">
      <p>{{ store.errorMessage }}</p>
      <button type="button" class="btn-secondary" :disabled="store.loading" @click="store.loadHistory()">
        重新加载
      </button>
    </div>
    <div v-else-if="store.historyList.length === 0" class="state-box empty-box">
      <p class="empty-title">暂无诊断历史</p>
      <p class="muted-tip">
        请先在<RouterLink to="/" class="inline-link">诊断工作台</RouterLink>
        完成一次波形分析并成功发起 AI 诊断，结果会自动归档到这里。
      </p>
    </div>
    <div v-else class="history-list">
      <article v-for="item in store.historyList" :key="item.id" class="history-item">
        <header class="item-head">
          <RouterLink class="item-title" :to="`/history/${item.id}`">
            <strong>#{{ item.id }} · {{ item.filename || '未命名文件' }}</strong>
          </RouterLink>
          <span class="item-time">{{ formatDateTime(item.created_at) }}</span>
        </header>

        <div class="item-badges">
          <span class="model-badge">{{ item.model || '未知模型' }}</span>
          <span v-if="isMockModel(item.model)" class="mock-badge">占位结果</span>
          <span v-if="!item.mapping" class="legacy-badge">旧记录（无映射）</span>
        </div>

        <p class="item-metrics">
          基频: {{ formatNumber(item.metrics?.freq_fundamental, 2, 'Hz') }} |
          Vpp: {{ formatNumber(item.metrics?.vpp, 4, 'V') }} |
          THD: {{ formatMetricsThd(item.metrics) }} |
          增益: {{ formatNumber(item.metrics?.gain_db, 2, 'dB') }}
        </p>

        <p class="item-diag">{{ truncateText(item.diagnosis, 180) || '该记录未保存诊断结论。' }}</p>

        <div class="item-actions">
          <RouterLink class="btn-secondary link-btn" :to="`/history/${item.id}`">
            查看详情
          </RouterLink>
          <RouterLink class="btn-secondary link-btn" :to="`/report/${item.id}`">
            报告预览
          </RouterLink>
          <button
            type="button"
            class="btn-secondary"
            :disabled="downloadingId !== null"
            @click="exportRecord(item.id)"
          >
            {{ downloadingId === item.id ? '导出中…' : '导出 Markdown' }}
          </button>
        </div>
      </article>
    </div>
  </section>
</template>

<style scoped>
.history-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 0.75rem;
  margin-bottom: 0.75rem;
}
.history-sub {
  margin: 0;
  font-size: 0.78rem;
  color: #64748b;
}
.error-banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
  background: #450a0a;
  border: 1px solid #b91c1c;
  color: #fecaca;
  border-radius: 6px;
  padding: 0.55rem 0.75rem;
  font-size: 0.82rem;
  margin-bottom: 0.75rem;
}
.state-box {
  padding: 1.25rem 0.5rem;
  text-align: center;
}
.error-box {
  color: #fca5a5;
  background: #1c0a0a;
  border: 1px dashed #7f1d1d;
  border-radius: 8px;
}
.empty-box {
  background: #0f172a;
  border: 1px dashed #334155;
  border-radius: 8px;
}
.empty-title {
  margin: 0 0 0.35rem;
  font-size: 0.92rem;
  color: #cbd5e1;
}
.inline-link {
  color: #38bdf8;
}
.history-list {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}
.history-item {
  background: #0f172a;
  border: 1px solid #334155;
  border-radius: 8px;
  padding: 0.85rem;
}
.history-item:hover {
  border-color: #0c4a6e;
}
.item-head {
  display: flex;
  justify-content: space-between;
  gap: 0.75rem;
  font-size: 0.85rem;
  color: #e2e8f0;
  margin-bottom: 0.35rem;
}
.item-title {
  color: #e2e8f0;
  text-decoration: none;
}
.item-title:hover {
  color: #38bdf8;
}
.item-time {
  color: #94a3b8;
  font-size: 0.78rem;
  white-space: nowrap;
}
.item-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  margin-bottom: 0.4rem;
}
.model-badge {
  font-size: 0.72rem;
  color: #94a3b8;
  background: #111827;
  border: 1px solid #334155;
  border-radius: 4px;
  padding: 0.05rem 0.35rem;
}
.mock-badge {
  font-size: 0.72rem;
  color: #fde68a;
  background: #78350f;
  border-radius: 4px;
  padding: 0.05rem 0.35rem;
}
.legacy-badge {
  font-size: 0.72rem;
  color: #cbd5e1;
  background: #1e293b;
  border-radius: 4px;
  padding: 0.05rem 0.35rem;
}
.item-metrics {
  font-size: 0.8rem;
  color: #38bdf8;
  margin: 0 0 0.45rem;
  line-height: 1.5;
}
.item-diag {
  margin: 0;
  font-size: 0.82rem;
  color: #cbd5e1;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.item-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-top: 0.7rem;
}
.link-btn {
  text-decoration: none;
  display: inline-flex;
  align-items: center;
}
</style>
