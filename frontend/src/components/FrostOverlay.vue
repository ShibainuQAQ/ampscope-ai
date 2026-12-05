<script setup lang="ts">
import { onBeforeUnmount, onMounted, watch } from 'vue'
import {
  createAmpScopeFrostController,
  type AmpScopeFrostController,
  type FrostMode,
  type UiTheme,
} from '../utils/frost'

const props = withDefaults(
  defineProps<{
    mode: FrostMode
    theme?: UiTheme
  }>(),
  {
    theme: 'claude',
  },
)

let controller: AmpScopeFrostController | null = null

onMounted(() => {
  controller = createAmpScopeFrostController(props.mode, props.theme)
})

watch(
  () => props.mode,
  (nextMode) => {
    controller?.setMode(nextMode)
  },
)

watch(
  () => props.theme,
  (nextTheme) => {
    controller?.setTheme(nextTheme)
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
