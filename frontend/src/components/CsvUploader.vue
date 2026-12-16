<script setup lang="ts">
import { runtime } from "../utils/runtime"
import { ref } from 'vue'
import { useSessionStore } from '../stores/session'

const store = useSessionStore()
const fileInput = ref<HTMLInputElement | null>(null)
const isDragging = ref(false)

function onFileChange(event: Event) {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (file) {
    void store.handleUpload(file)
  }
  target.value = ''
}

function onDrop(event: DragEvent) {
  isDragging.value = false
  const file = event.dataTransfer?.files?.[0]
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
    <h2 class="panel-title"><span class="panel-index">01</span>数据源</h2>
    <input
      ref="fileInput"
      type="file"
      accept=".csv"
      class="hidden-input"
      @change="onFileChange"
    />

    <div
      class="drop-zone"
      :class="{ dragging: isDragging }"
      @dragover.prevent="isDragging = true"
      @dragleave.prevent="isDragging = false"
      @drop.prevent="onDrop"
    >
      <button
        type="button"
        class="btn-primary upload-btn"
        :disabled="store.uploading"
        @click="triggerSelect"
      >
        <span v-if="store.uploading" class="btn-spinner" aria-hidden="true" />
        {{ store.uploading ? '上传并解析中...' : '选择或拖拽 CSV 文件' }}
      </button>
      <p class="drop-hint">{{ runtime?.cloud ? '只上传公开样本，所有访客可查看文件与诊断记录' : '支持示波器 / 仿真 CSV' }}</p>
    </div>

    <p v-if="store.fileId" class="reupload-tip">
      重新上传将清除当前波形、选区和指标
    </p>

    <div v-if="store.uploadError" class="alert-error" role="alert">
      {{ store.uploadError }}
    </div>

    <div v-if="store.fileId" class="meta-box">
      <p><strong>文件：</strong>{{ store.filename }}</p>
      <p><strong>总行数：</strong>{{ store.totalRows }}</p>
      <p><strong>列数：</strong>{{ store.columns.length }}</p>
    </div>

    <details v-if="store.previewRows.length > 0" class="preview-table-wrap">
      <summary>预览数据</summary>
      <table class="preview-table">
        <thead>
          <tr>
            <th v-for="col in store.columns" :key="col">{{ col }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, idx) in store.previewRows.slice(0, 5)" :key="idx">
            <td v-for="col in store.columns" :key="col">{{ row[col] }}</td>
          </tr>
        </tbody>
      </table>
    </details>
  </section>
</template>

<style scoped>
.hidden-input {
  display: none;
}
.drop-zone {
  border: 1px dashed var(--as-border-strong);
  border-radius: 9px;
  padding: 0.85rem 0.75rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.45rem;
  background: var(--as-input-bg);
  transition: border-color 0.18s ease, background-color 0.18s ease;
}
.drop-zone.dragging {
  border-color: var(--as-accent);
  background: color-mix(in srgb, var(--as-accent) 6%, var(--as-input-bg));
}
.upload-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.drop-hint {
  margin: 0;
  font-size: 0.75rem;
  color: var(--as-muted);
}
.reupload-tip {
  margin: 0.55rem 0 0;
  font-size: 0.76rem;
  color: #fbbf24;
  animation: fade-in-soft 0.4s ease both;
}
.alert-error {
  margin-top: 0.65rem;
  background: #7f1d1d;
  border: 1px solid #ef4444;
  color: #fecaca;
  border-radius: 8px;
  padding: 0.45rem 0.65rem;
  font-size: 0.8rem;
  line-height: 1.4;
  animation: shake-in 0.4s ease both;
}
.meta-box {
  margin-top: 0.75rem;
  font-size: 0.85rem;
  color: var(--as-text-sec);
  animation: fade-in-soft 0.24s ease both;
}
.meta-box p {
  margin: 0.2rem 0;
}
.preview-table-wrap {
  margin-top: 0.75rem;
  overflow-x: auto;
  max-height: 180px;
  animation: fade-in-soft 0.4s ease both;
}
.preview-table-wrap[open] .preview-table {
  animation: fade-in-soft 0.3s ease both;
}
.preview-table-wrap summary {
  cursor: pointer;
  font-size: .8rem;
  color: var(--as-text-sec);
  padding-block: 4px;
}
.preview-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.75rem;
}
.preview-table th,
.preview-table td {
  border: 1px solid var(--as-border);
  padding: 0.25rem 0.4rem;
  text-align: left;
  white-space: nowrap;
}
.preview-table th {
  background: var(--as-input-bg);
}
</style>
