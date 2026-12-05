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
  x += (targetX - x) * .33
  y += (targetY - y) * .33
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
  if (!dragging) idle = window.setTimeout(hide, 380)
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
  transition: opacity 200ms ease-out;
}
.pointer-halo[data-visible] { opacity: 1; }
.pointer-halo span {
  position: absolute;
  width: 26px;
  height: 26px;
  border: 1.5px solid color-mix(in srgb, var(--as-accent-soft) 88%, transparent);
  border-radius: 50%;
  box-shadow: 0 0 12px color-mix(in srgb, var(--as-accent-soft) 35%, transparent);
  transform: translate(-50%, -50%);
  transition: transform 230ms cubic-bezier(.16, 1, .3, 1), border-color 180ms ease-out;
}
.pointer-halo span::after {
  position: absolute;
  inset: -2px;
  border: 1px solid var(--as-accent-soft);
  border-radius: inherit;
  content: '';
  opacity: 0;
}
.pointer-halo[data-dragging] span {
  transform: translate(-50%, -50%) scale(1.45);
  border-color: var(--as-accent-soft);
}
.pointer-halo[data-dragging] span::after { animation: halo-pulse 620ms ease-out both; }
@keyframes halo-pulse {
  from { opacity: .75; transform: scale(.9); }
  to { opacity: 0; transform: scale(1.85); }
}
@media (prefers-reduced-motion: reduce) {
  .pointer-halo { display: none; }
}
</style>
