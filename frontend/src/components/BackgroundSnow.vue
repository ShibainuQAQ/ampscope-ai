<script setup lang="ts">
const flakes = Array.from({ length: 28 }, (_, index) => {
  const duration = 17 + (index * 5) % 14
  return {
    left: `${((index * 11) % 29 + 0.5) / 29 * 100}%`,
    size: `${3 + (index % 4)}px`,
    duration: `${duration}s`,
    delay: `-${((index * 13) % 29) / 29 * duration}s`,
    drift: `${index % 2 === 0 ? -28 : 36}px`,
  }
})
</script>

<template>
  <div class="background-snow" aria-hidden="true">
    <span
      v-for="flake in flakes"
      :key="flake.left"
      class="snowflake"
      :style="{
        left: flake.left,
        '--size': flake.size,
        '--duration': flake.duration,
        '--delay': flake.delay,
        '--drift': flake.drift,
      }"
    />
  </div>
</template>

<style scoped>
.background-snow {
  position: fixed;
  inset: 0;
  overflow: hidden;
  pointer-events: none;
}

.snowflake {
  position: absolute;
  top: -8px;
  width: var(--size);
  height: var(--size);
  border-radius: 50%;
  background: #a9c0d0;
  border: 1px solid #7795ab;
  box-shadow: 0 1px 2px rgba(80, 111, 134, 0.32);
  animation: snowfall var(--duration) linear var(--delay) infinite;
}

@keyframes snowfall {
  0% { transform: translate3d(0, 0, 0); }
  48% { transform: translate3d(var(--drift), 49dvh, 0); }
  100% { transform: translate3d(0, calc(100dvh + 16px), 0); }
}

@media (prefers-reduced-motion: reduce) {
  .background-snow {
    display: none;
  }
}
</style>
