<script setup lang="ts">
import type { UiTheme } from '../utils/frost'

defineProps<{ theme: UiTheme }>()
</script>

<template>
  <div class="ambient-color" :data-palette="theme" aria-hidden="true">
    <span class="ambient-color__wash"></span>
    <span class="ambient-color__wash ambient-color__wash--secondary"></span>
  </div>
</template>

<style scoped>
.ambient-color {
  position: fixed;
  inset: 0;
  overflow: hidden;
  pointer-events: none;
  contain: paint;
}

[data-palette="parchment"] {
  --ambient-first: #ffbd42f0;
  --ambient-second: #ff5c96df;
  --ambient-third: #735af0df;
  --ambient-fourth: #35b7ebd9;
}

[data-palette="claude"] {
  --ambient-first: #ff773ae8;
  --ambient-second: #f03375df;
  --ambient-third: #8848eddf;
  --ambient-fourth: #ffbc4fbb;
}

[data-palette="graphite"] {
  --ambient-first: #14c4dce8;
  --ambient-second: #8550f4ed;
  --ambient-third: #356df4df;
  --ambient-fourth: #29e0aebc;
}

[data-palette="ocean"] {
  --ambient-first: #258cffed;
  --ambient-second: #a357ffed;
  --ambient-third: #ff5fbaed;
  --ambient-fourth: #20e1f4cd;
}

.ambient-color__wash {
  position: absolute;
  inset: -36%;
  will-change: transform;
  backface-visibility: hidden;
  background:
    radial-gradient(ellipse at 42% 36%, var(--ambient-first) 7%, transparent 46%),
    radial-gradient(ellipse at 73% 64%, var(--ambient-second) 9%, transparent 44%);
  animation: ambient-sweep 6.5s ease-in-out -2.5s infinite alternate;
}

.ambient-color__wash--secondary {
  background:
    radial-gradient(ellipse at 64% 31%, var(--ambient-third) 6%, transparent 38%),
    radial-gradient(ellipse at 36% 69%, var(--ambient-fourth) 8%, transparent 42%);
  animation-duration: 9s;
  animation-delay: -4s;
  animation-direction: alternate-reverse;
}

@keyframes ambient-sweep {
  from { transform: translate3d(-24%, -12%, 0) rotate(-24deg) scale(1.12); }
  48% { transform: translate3d(5%, 14%, 0) rotate(19deg) scale(1.24, 0.91); }
  to { transform: translate3d(24%, -10%, 0) rotate(43deg) scale(1.02, 1.18); }
}

@media (prefers-reduced-motion: reduce) {
  .ambient-color__wash {
    animation: none;
  }
}

@media print {
  .ambient-color {
    display: none;
  }
}
</style>
