<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useSessionStore } from '../stores/session'
import { createMascotStageController, type MascotStageController } from '../utils/mascots'

const props = defineProps<{
  enabled: boolean
}>()

const stageRef = ref<HTMLDivElement | null>(null)
const store = useSessionStore()
let controller: MascotStageController | null = null

function mountStage() {
  if (controller || !stageRef.value || !props.enabled) return
  controller = createMascotStageController(stageRef.value)
}

function unmountStage() {
  controller?.destroy()
  controller = null
}

onMounted(() => {
  if (props.enabled) {
    mountStage()
  }
})

watch(
  () => props.enabled,
  (enabled) => {
    if (enabled) {
      mountStage()
    } else {
      unmountStage()
    }
  },
)

watch(
  () => store.uploading || store.waveformLoading || store.metricsLoading,
  (busy, prev) => {
    if (busy && !prev) {
      controller?.react('work')
    }
  },
)

watch(
  () => store.diagnosing,
  (diag, prev) => {
    if (diag && !prev) {
      controller?.react('think')
    }
  },
)

watch(
  () => store.metrics,
  (nextMetrics) => {
    if (nextMetrics) {
      controller?.react('success')
    }
  },
)

watch(
  () => store.uploadError || store.analysisError || store.selectionError,
  (err) => {
    if (err) {
      controller?.react('alert')
    }
  },
)

onBeforeUnmount(() => {
  unmountStage()
})
</script>

<template>
  <div v-show="enabled" ref="stageRef" class="ampscope-mascot-stage" aria-label="桌面像素宠物舞台" />
</template>

<style scoped>
.ampscope-mascot-stage {
  position: fixed;
  left: 20px;
  right: 20px;
  bottom: 0;
  height: 76px;
  pointer-events: none;
  z-index: 88;
}

.ampscope-mascot-stage :deep(.ampscope-mascot-actor) {
  position: absolute;
  left: 0;
  bottom: 0;
  width: 84px;
  height: 72px;
  pointer-events: auto;
  cursor: grab;
  touch-action: none;
  user-select: none;
  outline: none;
}

.ampscope-mascot-stage :deep(.ampscope-mascot-actor:focus-visible) {
  filter: drop-shadow(0 0 6px rgba(217, 119, 87, 0.7));
}

.ampscope-mascot-stage :deep(.ampscope-mascot-canvas) {
  width: 84px;
  height: 72px;
  display: block;
  image-rendering: pixelated;
  pointer-events: none;
}
</style>
