<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'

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
    fallback: '不可用',
  },
)

const display = ref('')
let frame = 0
let from = 0
let startedAt = 0
let reduceMotion = false

function format(number: number): string {
  return `${props.prefix}${number.toFixed(props.digits)}${props.suffix}`
}

function stop(): void {
  if (frame) cancelAnimationFrame(frame)
  frame = 0
}

function animateTo(to: number): void {
  stop()
  if (reduceMotion || props.duration <= 0) {
    from = to
    display.value = format(to)
    return
  }
  const start = from
  startedAt = performance.now()
  const step = (now: number) => {
    const progress = Math.min(1, (now - startedAt) / props.duration)
    const eased = 1 - Math.pow(1 - progress, 3)
    const current = start + (to - start) * eased
    display.value = format(current)
    if (progress < 1) {
      frame = requestAnimationFrame(step)
    } else {
      frame = 0
      from = to
      display.value = format(to)
    }
  }
  frame = requestAnimationFrame(step)
}

function sync(): void {
  const value = props.value
  if (value === null || value === undefined || !Number.isFinite(value)) {
    stop()
    from = 0
    display.value = props.fallback
    return
  }
  animateTo(value)
}

onMounted(() => {
  reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  sync()
})

watch(() => props.value, () => sync())

onBeforeUnmount(stop)
</script>

<template>
  <span class="animated-number">{{ display }}</span>
</template>

<style scoped>
.animated-number {
  font-variant-numeric: tabular-nums;
  transition: color 0.25s ease;
}
</style>
