<script setup lang="ts">
import { ref } from 'vue'
import { useSessionStore } from '../stores/session'

const store = useSessionStore()
const fileInput = ref<HTMLInputElement | null>(null)

function onFileChange(event: Event) {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (file) {
    void store.handleUpload(file)
  }
}

function triggerSelect() {
  fileInput.value?.click()
}
</script>

<template>
  <section class="panel-card">
    <h2 class="panel-title">1. 上传波形 CSV</h2>
    <input
      ref="fileInput"
      type="file"
      accept=".csv"
      class="hidden-input"
      @change="onFileChange"
    />
    <button type="button" class="btn-primary" :disabled="store.loading" @click="triggerSelect">
      {{ store.loading ? '解析中...' : '选择 CSV 文件' }}
    </button>

    <div v-if="store.fileId" class="meta-box">
      <p><strong>文件：</strong>{{ store.filename }}</p>
      <p><strong>总行数：</strong>{{ store.totalRows }}</p>
      <p><strong>列数：</strong>{{ store.columns.length }}</p>
    </div>

    <div v-if="store.previewRows.length > 0" class="preview-table-wrap">
      <table class="preview-table">
        <thead>
          <tr>
            <th v-for="col in store.columns" :key="col">{{ col }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, idx) in store.previewRows.slice(0, 4)" :key="idx">
            <td v-for="col in store.columns" :key="col">{{ row[col] }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<style scoped>
.hidden-input {
  display: none;
}
.meta-box {
  margin-top: 0.75rem;
  font-size: 0.85rem;
  color: #cbd5e1;
}
.meta-box p {
  margin: 0.2rem 0;
}
.preview-table-wrap {
  margin-top: 0.75rem;
  overflow-x: auto;
  max-height: 160px;
}
.preview-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.75rem;
}
.preview-table th,
.preview-table td {
  border: 1px solid #334155;
  padding: 0.25rem 0.4rem;
  text-align: left;
  white-space: nowrap;
}
.preview-table th {
  background: #1e293b;
}
</style>
