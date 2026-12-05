<script setup lang="ts">
import { computed } from 'vue'
import { escapeHtml, renderSafeMarkdown } from '../utils/markdown'

const props = withDefaults(
  defineProps<{
    source?: string | null
    emptyText?: string
  }>(),
  {
    source: '',
    emptyText: '暂无内容。',
  },
)

const html = computed(() => {
  const text = (props.source ?? '').trim()
  if (!text) {
    return `<p class="markdown-empty">${escapeHtml(props.emptyText)}</p>`
  }
  return renderSafeMarkdown(text)
})
</script>

<template>
  <div class="markdown-body" v-html="html" />
</template>

<style scoped>
.markdown-body {
  font-size: 0.86rem;
  line-height: 1.65;
  color: #e2e8f0;
  word-break: break-word;
}
.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3),
.markdown-body :deep(h4),
.markdown-body :deep(h5),
.markdown-body :deep(h6) {
  color: #f1f5f9;
  margin: 0.9rem 0 0.45rem;
  line-height: 1.35;
}
.markdown-body :deep(h1) {
  font-size: 1.15rem;
}
.markdown-body :deep(h2) {
  font-size: 1.02rem;
}
.markdown-body :deep(h3) {
  font-size: 0.94rem;
}
.markdown-body :deep(p) {
  margin: 0.45rem 0;
}
.markdown-body :deep(ul),
.markdown-body :deep(ol) {
  margin: 0.45rem 0;
  padding-left: 1.35rem;
}
.markdown-body :deep(li) {
  margin: 0.22rem 0;
}
.markdown-body :deep(blockquote) {
  margin: 0.6rem 0;
  padding: 0.35rem 0.75rem;
  border-left: 3px solid var(--as-accent);
  background: var(--as-input-bg);
  color: var(--as-text-sec);
}
.markdown-body :deep(pre) {
  margin: 0.6rem 0;
  padding: 0.65rem 0.75rem;
  background: var(--as-input-bg);
  border: 1px solid var(--as-border);
  border-radius: 6px;
  overflow-x: auto;
}
.markdown-body :deep(code) {
  font-family: 'Cascadia Code', Consolas, 'Courier New', monospace;
  font-size: 0.82rem;
  background: var(--as-input-bg);
  border: 1px solid var(--as-border);
  border-radius: 4px;
  padding: 0.05rem 0.3rem;
}
.markdown-body :deep(pre code) {
  background: none;
  border: none;
  padding: 0;
}
.markdown-body :deep(table) {
  width: 100%;
  border-collapse: collapse;
  margin: 0.6rem 0;
  font-size: 0.8rem;
}
.markdown-body :deep(th),
.markdown-body :deep(td) {
  border: 1px solid var(--as-border);
  padding: 0.35rem 0.5rem;
  text-align: left;
  vertical-align: top;
}
.markdown-body :deep(th) {
  background: var(--as-input-bg);
  color: var(--as-text-sec);
  font-weight: 600;
}
.markdown-body :deep(a) {
  color: var(--as-accent-soft);
}
.markdown-body :deep(hr) {
  border: none;
  border-top: 1px solid var(--as-border);
  margin: 0.9rem 0;
}
.markdown-body :deep(.markdown-empty) {
  margin: 0;
  color: #94a3b8;
}
</style>
