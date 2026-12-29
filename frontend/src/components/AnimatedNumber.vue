<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    value: number | null | undefined
    digits?: number
    duration?: number
    prefix?: string
    suffix?: string
    fallback?: string
  }>(),
  {
    digits: 2,
    duration: 700,
    prefix: '',
    suffix: '',
    fallback: '—',
  },
)

const displayValue = computed(() => {
  const { value, prefix, digits, suffix } = props
  if (value == null || !Number.isFinite(value)) return props.fallback
  return `${prefix}${value.toFixed(digits)}${suffix}`
})
</script>

<template>
  <span class="tabular-nums">{{ displayValue }}</span>
</template>
