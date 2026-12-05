<script setup lang="ts">
import { onBeforeUnmount, onMounted, watch } from 'vue'
import {
  createAmpScopeFrostController,
  type AmpScopeFrostController,
  type FrostMode,
} from '../utils/frost'

const props = defineProps<{
  mode: FrostMode
}>()

let controller: AmpScopeFrostController | null = null

onMounted(() => {
  controller = createAmpScopeFrostController(props.mode)
})

watch(
  () => props.mode,
  (nextMode) => {
    controller?.setMode(nextMode)
  },
)

onBeforeUnmount(() => {
  controller?.destroy()
  controller = null
})
</script>

<template>
  <span class="frost-anchor" aria-hidden="true" />
</template>

<style scoped>
.frost-anchor {
  display: none;
}
</style>
