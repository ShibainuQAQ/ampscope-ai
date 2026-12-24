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
  <section class="panel-card history-shell">
    <div class="history-header">
      <div>
        <h2 class="panel-title">诊断历史</h2>
        <p class="history-sub">
          共 {{ store.historyList.length }} 条记录 · 点击条目查看详情，或直接导出 Markdown 报告
        </p>
      </div>
      <button
        type="button"
        class="btn-secondary refresh-btn"
        :disabled="store.loading"
        :aria-busy="store.loading"
        @click="store.loadHistory()"
      >
        <span v-if="store.loading" class="btn-spinner" aria-hidden="true" />
        {{ store.loading ? '加载中…' : '刷新列表' }}
      </button>
    </div>

    <div v-if="downloadError" class="error-banner" role="alert">
      {{ downloadError }}
      <button type="button" class="btn-secondary" @click="downloadError = null">关闭</button>
    </div>

    <div
      v-if="store.loading"
      class="history-list skeleton-list"
      aria-busy="true"
      aria-label="正在加载历史记录"
    >
      <div v-for="n in 3" :key="n" class="history-item skeleton-item">
        <span class="skeleton skeleton-line" style="width: 38%; height: 12px" />
        <span class="skeleton skeleton-line" style="width: 22%" />
        <span class="skeleton skeleton-line" style="width: 72%" />
        <span class="skeleton skeleton-line" style="width: 54%" />
      </div>
    </div>

    <div v-else-if="store.errorMessage" class="state-box error-box" role="alert">
      <p>{{ store.errorMessage }}</p>
      <button
        type="button"
        class="btn-secondary"
        :disabled="store.loading"
        @click="store.loadHistory()"
      >
        重新加载
      </button>
    </div>

    <div v-else-if="store.historyList.length === 0" class="state-box empty-box">
      <p class="empty-title">还没有保存过诊断记录</p>
      <p class="muted-tip">
        回<RouterLink to="/" class="inline-link">工作台</RouterLink>
        导入一段波形、做一次 AI 诊断，结论就会自动留在这里。
      </p>
    </div>

    <div v-else class="history-list">
      <article
        v-for="(item, index) in store.historyList"
        :key="item.id"
        class="history-item"
        :style="{ '--i': index }"
      >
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
            :aria-busy="downloadingId === item.id"
            @click="exportRecord(item.id)"
          >
            <span v-if="downloadingId === item.id" class="btn-spinner dark" aria-hidden="true" />
            {{ downloadingId === item.id ? '导出中…' : '导出 Markdown' }}
          </button>
        </div>
      </article>
    </div>
  </section>
</template>

<style scoped>
.history-shell {
  max-width: 1120px;
  margin: 0 auto;
}
.history-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 0.75rem;
  margin-bottom: 0.75rem;
}
.refresh-btn {
  display: inline-flex;
  align-items: center;
  gap: 7px;
}
.history-sub {
  margin: 0;
  font-size: 0.78rem;
  color: var(--as-muted);
}
.error-banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
  padding: 0.55rem 0.75rem;
  font-size: 0.82rem;
  margin-bottom: 0.75rem;
  animation: shake-in 0.4s ease both;
}
.state-box .muted-tip { color: var(--as-text-sec); }
.state-box {
  padding: 1.6rem 0.75rem;
  text-align: center;
  border-radius: var(--as-radius-sm);
  animation: fade-in-soft 0.24s ease both;
}
.error-box {
  color: var(--as-danger-text);
  background: var(--as-danger-bg);
  border: 1px dashed var(--as-danger-border);
}
.empty-box {
  background: var(--as-input-bg);
  border: 1px dashed var(--as-border-strong);
}
.empty-title {
  margin: 0 0 0.35rem;
  font-size: 0.95rem;
  font-weight: 500;
  color: var(--as-text);
}
.inline-link {
  color: var(--as-accent);
  text-decoration: none;
}
.history-list {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}
.skeleton-list .skeleton-item {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  animation: none;
}
.history-item {
  position: relative;
  background: var(--as-card-bg);
  border: 1px solid var(--as-border);
  border-radius: var(--as-radius-sm);
  padding: 0.9rem;
  animation: rise-in 0.3s var(--as-ease-out) both;
  animation-delay: calc(var(--i, 0) * 35ms);
  transition: border-color 0.18s ease, box-shadow 0.18s ease;
}
.history-item:hover {
  border-color: var(--as-border-strong);
  box-shadow: var(--as-card-shadow);
}
.item-head {
  display: flex;
  justify-content: space-between;
  gap: 0.75rem;
  font-size: 0.85rem;
  color: var(--as-text-sec);
  margin-bottom: 0.35rem;
}
.item-title {
  color: var(--as-text);
  text-decoration: none;
  transition: color 0.2s ease;
}
.item-title:hover {
  color: var(--as-accent-soft);
}
.item-time {
  color: var(--as-muted);
  font-size: 0.78rem;
  white-space: nowrap;
}
.item-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  margin-bottom: 0.4rem;
}
.model-badge,
.mock-badge,
.legacy-badge {
  font-size: 0.72rem;
  color: var(--as-text-sec);
  background: var(--as-input-bg);
  border: 1px solid var(--as-border);
  border-radius: 999px;
  padding: 1px 8px;
}
.item-metrics {
  font-size: 0.8rem;
  color: var(--as-text-sec);
  margin: 0 0 0.45rem;
  line-height: 1.5;
}
.item-diag {
  margin: 0;
  font-size: 0.82rem;
  color: var(--as-text-sec);
  line-height: 1.55;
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
  padding-top: 0.65rem;
  border-top: 1px solid var(--as-border);
}
.link-btn {
  text-decoration: none;
  display: inline-flex;
  align-items: center;
}
.item-actions .btn-secondary {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.btn-spinner.dark {
  border-color: color-mix(in srgb, var(--as-text-sec) 35%, transparent);
  border-top-color: var(--as-text);
}
</style>
