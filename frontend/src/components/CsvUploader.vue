<script setup lang="ts">
import { runtime } from '../utils/runtime'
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
    <h2 class="panel-title">导入波形</h2>
    <input
      ref="fileInput"
      type="file"
      accept=".csv"
      class="hidden-input"
      @change="onFileChange"
    />

    <div
      v-if="!store.fileId"
      class="drop-zone"
      :class="{ dragging: isDragging }"
      @dragover.prevent="isDragging = true"
      @dragleave.prevent="isDragging = false"
      @drop.prevent="onDrop"
    >
      <svg class="drop-icon" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
        <polyline points="17 8 12 3 7 8" />
        <line x1="12" y1="3" x2="12" y2="15" />
      </svg>
      <button
        type="button"
        class="btn-primary upload-btn"
        :disabled="store.uploading"
        @click="triggerSelect"
      >
        <span v-if="store.uploading" class="btn-spinner" aria-hidden="true" />
        {{ store.uploading ? '上传并解析中…' : '选择或拖入 CSV 文件' }}
      </button>
      <p class="drop-hint">支持示波器或仿真软件导出的表格</p>
    </div>

    <p v-if="store.uploadError" class="alert-error" role="alert">
      {{ store.uploadError }}
    </p>

    <div
      v-if="store.fileId"
      class="file-card"
      :class="{ dragging: isDragging }"
      @dragover.prevent="isDragging = true"
      @dragleave.prevent="isDragging = false"
      @drop.prevent="onDrop"
    >
      <button type="button" class="btn-secondary replace-btn" :disabled="store.uploading" @click="triggerSelect">
        {{ store.uploading ? '上传中…' : '更换文件' }}
      </button>
      <p class="file-name" :title="store.filename">{{ store.filename }}</p>
      <p class="file-meta">{{ store.totalRows }} 行 · {{ store.columns.length }} 列</p>
      <details v-if="store.previewRows.length > 0" class="preview-table-wrap">
        <summary>查看前 5 行数据</summary>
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
      <p class="reupload-tip">可直接拖入新 CSV 替换</p>
    </div>
    <p v-else-if="runtime?.cloud" class="muted-tip cloud-tip">
      共享环境中请仅使用公开样本。
    </p>
  </section>
</template>

<style scoped>
.hidden-input {
  display: none;
}
.drop-zone {
  border: 1px dashed var(--as-border-strong);
  border-radius: var(--as-radius-sm);
  padding: 1rem 0.75rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
  background: var(--as-input-bg);
  color: var(--as-muted);
  transition: border-color 0.18s ease, background-color 0.18s ease, color 0.18s ease;
}
.file-card.dragging,
.drop-zone.dragging {
  border-color: var(--as-accent);
  background: var(--as-accent-faint);
  color: var(--as-accent);
}
.drop-icon {
  color: inherit;
}
.upload-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 0.82rem;
}
.drop-hint {
  margin: 0;
  font-size: 0.74rem;
  color: var(--as-muted);
  text-align: center;
}
.alert-error {
  margin-top: 0.6rem;
  padding: 0.45rem 0.65rem;
  font-size: 0.78rem;
  line-height: 1.4;
}
.replace-btn {
  float: right;
  margin-left: 6px;
  padding: 3px 6px;
  font-size: 0.74rem;
}
.file-card {
  display: flow-root;
  padding: 0.6rem 0.7rem;
  border: 1px solid var(--as-border);
  border-radius: var(--as-radius-sm);
  background: var(--as-input-bg);
}
.file-name {
  margin: 0;
  font-size: 0.82rem;
  font-weight: 500;
  color: var(--as-text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.file-meta {
  margin: 0.15rem 0 0;
  font: 0.72rem var(--as-mono);
  color: var(--as-muted);
}
.reupload-tip {
  margin: 0.5rem 0 0;
  font-size: 0.72rem;
  color: var(--as-muted);
}
.cloud-tip {
  margin: 0.6rem 0 0;
  font-size: 0.74rem;
}
.preview-table-wrap {
  margin-top: 0.5rem;
  overflow-x: auto;
  max-height: 180px;
}
.preview-table-wrap summary {
  cursor: pointer;
  font-size: 0.76rem;
  color: var(--as-text-sec);
  padding-block: 3px;
}
.preview-table-wrap summary:hover {
  color: var(--as-accent);
}
.preview-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.74rem;
}
.preview-table th,
.preview-table td {
  border: 1px solid var(--as-border);
  padding: 0.22rem 0.38rem;
  text-align: left;
  white-space: nowrap;
}
.preview-table th {
  background: var(--as-sub-bg);
  color: var(--as-text-sec);
}
.file-meta, .preview-table td {
  font-family: var(--as-mono);
  font-variant-numeric: tabular-nums;
}
</style>
