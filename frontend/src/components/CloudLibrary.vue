<script setup lang="ts">
import { runtime } from "../utils/runtime"
import { onMounted, ref, watch } from 'vue'
import {
  deleteUploadedCsv,
  fetchUploads,
  type UploadedFileInfo,
} from '../api/client'
import { extractErrorMessage } from '../api/errors'
import { useSessionStore } from '../stores/session'

const store = useSessionStore()
const files = ref<UploadedFileInfo[]>([])
const loading = ref(false)
const openingId = ref<string | null>(null)
const deletingId = ref<string | null>(null)
const errorMessage = ref('')

async function refresh() {
  loading.value = true
  errorMessage.value = ''
  try {
    files.value = await fetchUploads()
  } catch (err: unknown) {
    errorMessage.value = extractErrorMessage(err, '波形列表加载失败')
  } finally {
    loading.value = false
  }
}

async function openFile(file: UploadedFileInfo) {
  if (store.uploading || openingId.value) return
  openingId.value = file.file_id
  errorMessage.value = ''
  await store.loadCloudFile(file.file_id)
  if (store.fileId === file.file_id && !store.uploadError) {
    await store.applyMapping()
  }
  openingId.value = null
}

async function removeFile(file: UploadedFileInfo) {
  if (!window.confirm(`确定从本机删除“${file.filename}”吗？此操作不可撤销。`)) return
  deletingId.value = file.file_id
  errorMessage.value = ''
  try {
    await deleteUploadedCsv(file.file_id)
    if (store.fileId === file.file_id) store.resetWaveform()
    await refresh()
  } catch (err: unknown) {
    errorMessage.value = extractErrorMessage(err, '删除本机波形失败')
  } finally {
    deletingId.value = null
  }
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

function formatTime(value: string): string {
  return new Date(value).toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
}

onMounted(refresh)
watch(() => store.fileId, (value, previous) => {
  if (value && value !== previous) void refresh()
})
</script>

<template>
  <section class="panel-card cloud-library" aria-labelledby="cloud-library-title">
    <div class="library-heading">
      <h2 id="cloud-library-title" class="panel-title">
        {{ runtime?.cloud ? '共享波形库' : '本机波形库' }}
      </h2>
      <button
        type="button"
        class="refresh-button"
        :disabled="loading"
        title="刷新波形列表"
        @click="refresh"
      >
        {{ loading ? '同步中' : '刷新' }}
      </button>
    </div>
    <p class="library-caption">
      {{ runtime?.cloud ? '上传后自动保存，换设备也能打开' : '导入过的文件会留在这里，点击可直接重开' }}
    </p>

    <p v-if="errorMessage" class="library-error" role="alert">{{ errorMessage }}</p>
    <p v-else-if="!loading && files.length === 0" class="library-empty">
      暂无波形。导入的 CSV 会保存在这里。
    </p>

    <ul v-if="files.length" class="file-list">
      <li v-for="file in files" :key="file.file_id" class="file-item">
        <button
          type="button"
          class="file-open"
          :class="{ active: store.fileId === file.file_id }"
          :disabled="store.uploading || deletingId !== null"
          :title="`加载 ${file.filename}`"
          @click="openFile(file)"
        >
          <span class="file-name">{{ file.filename }}</span>
          <span class="file-meta">
            {{ openingId === file.file_id ? '正在加载…' : `${formatSize(file.size_bytes)} · ${formatTime(file.uploaded_at)}` }}
          </span>
        </button>
        <button
          type="button"
          v-if="runtime?.cloud === false"
          class="file-delete"
          :disabled="deletingId !== null || openingId !== null"
          :title="`删除 ${file.filename}`"
          :aria-label="`删除 ${file.filename}`"
          @click="removeFile(file)"
        >
          {{ deletingId === file.file_id ? '…' : '×' }}
        </button>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.cloud-library {
  gap: 0;
}
.library-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.refresh-button {
  padding: 2px 0;
  border: 0;
  background: transparent;
  color: var(--as-muted);
  font-size: 11px;
}
.refresh-button:hover {
  color: var(--as-accent);
}
.library-caption {
  margin: 6px 0 10px;
  color: var(--as-muted);
  font-size: 11px;
  line-height: 1.5;
}
.library-empty,
.library-error {
  margin: 4px 0 0;
  font-size: 12px;
  line-height: 1.6;
}
.library-empty {
  color: var(--as-muted);
}
.library-error {
  color: var(--as-danger-text);
  background: var(--as-danger-bg);
  border: 1px solid var(--as-danger-border);
  border-radius: var(--as-radius-sm);
  padding: 0.4rem 0.6rem;
}
.file-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 160px;
  margin: 0;
  padding: 0;
  overflow-y: auto;
  list-style: none;
}
.file-item {
  position: relative;
  display: flex;
  align-items: stretch;
  min-width: 0;
  border: 1px solid var(--as-border);
  border-radius: var(--as-radius-sm);
  background: var(--as-input-bg);
  transition: border-color 0.18s ease, background-color 0.18s ease;
}
.file-item::before {
  content: '';
  position: absolute;
  left: 0;
  top: 8px;
  bottom: 8px;
  width: 3px;
  border-radius: 3px;
  background: var(--as-accent);
  opacity: 0;
  transition: opacity 0.18s ease;
}
.file-item:hover {
  border-color: var(--as-border-strong);
}
.file-item:has(.file-open.active) {
  background: var(--as-accent-faint);
  border-color: var(--as-badge-border);
}
.file-item:has(.file-open.active)::before {
  opacity: 1;
}
.file-open {
  flex: 1;
  min-width: 0;
  padding: 8px 4px 8px 10px;
  border: 0;
  background: transparent;
  text-align: left;
  cursor: pointer;
  color: inherit;
  font: inherit;
}
.file-open.active {
  color: var(--as-accent);
}
.file-name,
.file-meta {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.file-name {
  color: var(--as-text-sec);
  font-size: 12px;
  font-weight: 500;
}
.file-open.active .file-name {
  color: var(--as-accent);
}
.file-meta {
  margin-top: 3px;
  color: var(--as-muted);
  font: 10px var(--as-mono);
}
.file-delete {
  flex: none;
  width: 28px;
  margin: 4px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--as-muted);
  font-size: 15px;
  cursor: pointer;
  opacity: 0;
  transition: opacity 0.15s ease, color 0.15s ease, background-color 0.15s ease;
}
.file-item:hover .file-delete,
.file-delete:focus-visible {
  opacity: 1;
}
.file-delete:hover {
  color: var(--as-danger-text);
  background: var(--as-danger-bg);
}
</style>
