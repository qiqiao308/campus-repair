<template>
  <div ref="elRef" :style="{ height, width: '100%' }"></div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  option: { type: Object, required: true },
  height: { type: String, default: '260px' },
})

const elRef = ref(null)
let chart = null
let observer = null

onMounted(() => {
  chart = echarts.init(elRef.value)
  chart.setOption(props.option)
  observer = new ResizeObserver(() => chart?.resize())
  observer.observe(elRef.value)
})

watch(
  () => props.option,
  (value) => chart?.setOption(value, true),
  { deep: true },
)

onBeforeUnmount(() => {
  observer?.disconnect()
  chart?.dispose()
  chart = null
})
</script>
