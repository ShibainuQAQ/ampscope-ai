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
  --ambient-first: #ffc457b8;
  --ambient-second: #e781a4a8;
  --ambient-third: #8178d77d;
  --ambient-fourth: #ffe7a2bc;
}

[data-palette="claude"] {
  --ambient-first: #ed6f397a;
  --ambient-second: #ae3d636e;
  --ambient-third: #884bb35c;
  --ambient-fourth: #f2a34e70;
}

[data-palette="graphite"] {
  --ambient-first: #4e97a580;
  --ambient-second: #8056c478;
  --ambient-third: #4274b585;
  --ambient-fourth: #4bb69761;
}

[data-palette="ocean"] {
  --ambient-first: #2a92df9c;
  --ambient-second: #8266e580;
  --ambient-third: #30b6c593;
  --ambient-fourth: #507be78c;
}

.ambient-color__wash {
  position: absolute;
  inset: -25%;
  background:
    radial-gradient(ellipse at 23% 19%, var(--ambient-first), transparent 45%),
    radial-gradient(ellipse at 83% 67%, var(--ambient-second), transparent 47%);
  animation: ambient-drift 17s ease-in-out infinite alternate;
}

.ambient-color__wash--secondary {
  background:
    radial-gradient(ellipse at 68% 20%, var(--ambient-third), transparent 42%),
    radial-gradient(ellipse at 24% 79%, var(--ambient-fourth), transparent 43%);
  animation-duration: 23s;
  animation-delay: -9s;
  animation-direction: alternate-reverse;
}

@keyframes ambient-drift {
  from { transform: translate3d(-9%, -5%, 0) rotate(-9deg) scale(1.04); }
  to { transform: translate3d(9%, 7%, 0) rotate(10deg) scale(1.16); }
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
