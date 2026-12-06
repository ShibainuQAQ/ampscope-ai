<script setup lang="ts">
const flakes = Array.from({ length: 28 }, (_, index) => {
  const duration = 17 + (index * 5) % 14
  return {
    left: `${((index * 11) % 29 + 0.5) / 29 * 100}%`,
    size: `${5 + (index % 5)}px`,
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
  top: -12px;
  width: var(--size);
  height: var(--size);
  border-radius: 50%;
  background: radial-gradient(circle at 36% 30%, #fff 18%, #d1efff 58%, #82b0cb 100%);
  border: 1px solid #4e768f;
  box-shadow: 0 1px 3px rgba(39, 67, 89, 0.55);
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
