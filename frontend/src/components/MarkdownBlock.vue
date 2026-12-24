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
  color: var(--as-text-sec);
  word-break: break-word;
  animation: fade-in-soft 0.2s ease both;
}
.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3),
.markdown-body :deep(h4),
.markdown-body :deep(h5),
.markdown-body :deep(h6) {
  color: var(--as-text);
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
  border-left: 2px solid var(--as-border-strong);
  border-radius: 0;
  background: transparent;
  color: var(--as-muted);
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
  text-decoration: none;
  border-bottom: 1px dashed color-mix(in srgb, var(--as-accent-soft) 45%, transparent);
  transition: color 0.2s ease, border-color 0.2s ease;
}
.markdown-body :deep(a:hover) {
  color: var(--as-text);
  border-bottom-color: var(--as-text);
}
.markdown-body :deep(hr) {
  border: none;
  border-top: 1px solid var(--as-border);
  margin: 0.9rem 0;
}
.markdown-body :deep(.markdown-empty) {
  margin: 0;
  color: var(--as-muted);
}
.markdown-body :deep(tbody tr) {
  animation: fade-in-soft 0.2s ease both;
  transition: background-color 0.2s ease;
}
.markdown-body :deep(tbody tr:nth-child(2)) { animation-delay: 0.05s; }
.markdown-body :deep(tbody tr:nth-child(3)) { animation-delay: 0.1s; }
.markdown-body :deep(tbody tr:nth-child(4)) { animation-delay: 0.15s; }
.markdown-body :deep(tbody tr:nth-child(5)) { animation-delay: 0.2s; }
.markdown-body :deep(tbody tr:nth-child(6)) { animation-delay: 0.25s; }
.markdown-body :deep(tbody tr:hover) {
  background: color-mix(in srgb, var(--as-accent-soft) 6%, transparent);
}
</style>
