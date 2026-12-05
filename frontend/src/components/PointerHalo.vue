<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'

const halo = ref<HTMLElement | null>(null)
let preferences: MediaQueryList
let frame = 0
let idle = 0
let x = 0
let y = 0
let targetX = 0
let targetY = 0
let active = false

function render() {
  frame = 0
  x += (targetX - x) * .46
  y += (targetY - y) * .46
  halo.value?.style.setProperty('transform', `translate3d(${x}px, ${y}px, 0)`)
  if (Math.hypot(targetX - x, targetY - y) > .6) frame = requestAnimationFrame(render)
}

function hide() {
  active = false
  clearTimeout(idle)
  cancelAnimationFrame(frame)
  frame = 0
  halo.value?.removeAttribute('data-visible')
  halo.value?.removeAttribute('data-dragging')
}

function follow(event: PointerEvent) {
  if (event.pointerType !== 'mouse' || !preferences.matches) return
  targetX = event.clientX
  targetY = event.clientY
  const dragging = (event.buttons & 1) !== 0
  if (!active) {
    x = targetX
    y = targetY
    halo.value?.setAttribute('data-visible', '')
    active = true
  }
  halo.value?.toggleAttribute('data-dragging', dragging)
  if (!frame) frame = requestAnimationFrame(render)
  clearTimeout(idle)
  if (!dragging) idle = window.setTimeout(hide, 280)
}

onMounted(() => {
  preferences = window.matchMedia('(any-pointer: fine) and (prefers-reduced-motion: no-preference)')
  preferences.addEventListener('change', hide)
  window.addEventListener('pointermove', follow, { passive: true })
  window.addEventListener('pointerdown', follow, { passive: true })
  window.addEventListener('pointerup', follow, { passive: true })
  window.addEventListener('pointercancel', hide)
  window.addEventListener('blur', hide)
  document.documentElement.addEventListener('pointerleave', hide)
})

onBeforeUnmount(() => {
  hide()
  preferences.removeEventListener('change', hide)
  window.removeEventListener('pointermove', follow)
  window.removeEventListener('pointerdown', follow)
  window.removeEventListener('pointerup', follow)
  window.removeEventListener('pointercancel', hide)
  window.removeEventListener('blur', hide)
  document.documentElement.removeEventListener('pointerleave', hide)
})
</script>

<template>
  <div ref="halo" class="pointer-halo" aria-hidden="true"><span /></div>
</template>

<style scoped>
.pointer-halo {
  position: fixed;
  inset: 0 auto auto 0;
  z-index: 100;
  pointer-events: none;
  opacity: 0;
  transition: opacity 140ms ease-out;
}
.pointer-halo[data-visible] { opacity: 1; }
.pointer-halo span {
  position: absolute;
  width: 17px;
  height: 17px;
  border: 1px solid color-mix(in srgb, var(--as-accent-soft) 68%, transparent);
  border-radius: 50%;
  transform: translate(-50%, -50%);
  transition: transform 140ms ease-out, border-color 140ms ease-out;
}
.pointer-halo[data-dragging] span {
  transform: translate(-50%, -50%) scale(1.24);
  border-color: var(--as-accent-soft);
}
@media (prefers-reduced-motion: reduce) {
  .pointer-halo { display: none; }
}
</style>
