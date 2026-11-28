<template>
  <span class="pill" :class="meta.tone">{{ meta.label }}</span>
</template>

<script setup>
import { computed } from 'vue'
import { STATUS_META } from '../utils/enums'

const props = defineProps({
  status: { type: String, default: '' },
  label: { type: String, default: '' },
})

const meta = computed(() => {
  const found = STATUS_META[props.status]
  return found ? { ...found, label: props.label || found.label } : { label: props.label || props.status || '未知', tone: 'gray' }
})
</script>
