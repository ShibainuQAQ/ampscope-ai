<script setup lang="ts">
import { onMounted } from 'vue'
import { useSessionStore } from '../stores/session'

const store = useSessionStore()

onMounted(() => {
  void store.loadHistory()
})
</script>

<template>
  <section class="panel-card">
    <div class="history-header">
      <h2 class="panel-title">诊断历史记录</h2>
      <button type="button" class="btn-secondary" :disabled="store.loading" @click="store.loadHistory()">
        刷新列表
      </button>
    </div>

    <div v-if="store.loading" class="muted-tip">加载历史记录中...</div>
    <div v-else-if="store.historyList.length === 0" class="muted-tip">
      暂无诊断历史，请先在工作台完成一次波形分析与 AI 诊断。
    </div>
    <div v-else class="history-list">
      <article v-for="item in store.historyList" :key="item.id" class="history-item">
        <header class="item-head">
          <strong>#{{ item.id }} · {{ item.filename }}</strong>
          <span>{{ item.created_at }} · {{ item.model }}</span>
        </header>
        <p class="item-metrics">
          基频: {{ item.metrics.freq_fundamental == null ? '不可用' : `${item.metrics.freq_fundamental} Hz` }} |
          Vpp: {{ item.metrics.vpp }} V |
          THD: {{ item.metrics.thd_percent == null ? '不可用' : `${item.metrics.thd_percent}%` }}
        </p>
        <pre class="item-diag">{{ item.diagnosis }}</pre>
      </article>
    </div>
  </section>
</template>

<style scoped>
.history-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.75rem;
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
.item-head {
  display: flex;
  justify-content: space-between;
  font-size: 0.85rem;
  color: #e2e8f0;
  margin-bottom: 0.4rem;
}
.item-metrics {
  font-size: 0.8rem;
  color: #38bdf8;
  margin: 0 0 0.5rem;
}
.item-diag {
  white-space: pre-wrap;
  word-break: break-word;
  margin: 0;
  font-size: 0.84rem;
  color: #cbd5e1;
  font-family: inherit;
}
</style>
