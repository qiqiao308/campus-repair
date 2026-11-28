<template>
  <div class="empty">
    <div class="circle"><AppIcon :name="icon" :size="24" /></div>
    <div class="title">{{ title }}</div>
    <div class="text">{{ text }}</div>
    <slot />
  </div>
</template>

<script setup>
import AppIcon from './AppIcon.vue'

defineProps({
  icon: { type: String, default: 'clipboard' },
  title: { type: String, default: '暂无数据' },
  text: { type: String, default: '' },
})
</script>

<style scoped>
.title { font-weight: 600; color: var(--ink-2); font-size: 14px; }
.text { font-size: 12.5px; margin-top: 6px; color: var(--muted); }
</style>
