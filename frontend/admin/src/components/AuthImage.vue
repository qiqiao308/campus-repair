<template>
  <div class="auth-image" :style="{ width: width, height: height }">
    <img v-if="src" :src="src" :alt="alt" @load="loaded = true" />
    <div v-else class="placeholder">
      <AppIcon name="image" :size="18" />
    </div>
  </div>
</template>

<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import http from '../utils/request'
import AppIcon from './AppIcon.vue'

const props = defineProps({
  id: { type: String, default: '' },
  alt: { type: String, default: '现场照片' },
  width: { type: String, default: '100%' },
  height: { type: String, default: '100%' },
})

const src = ref('')
const loaded = ref(false)
let currentUrl = ''

async function load(id) {
  if (currentUrl) {
    URL.revokeObjectURL(currentUrl)
    currentUrl = ''
  }
  src.value = ''
  if (!id) return
  try {
    const blob = await http.get(`/files/${id}`, { responseType: 'blob', silent: true })
    currentUrl = URL.createObjectURL(blob)
    src.value = currentUrl
  } catch {
    src.value = ''
  }
}

watch(() => props.id, (value) => load(value), { immediate: true })

onBeforeUnmount(() => {
  if (currentUrl) URL.revokeObjectURL(currentUrl)
})
</script>

<style scoped>
.auth-image { overflow: hidden; border-radius: 12px; background: #f2efe7; position: relative; }
.auth-image img { width: 100%; height: 100%; object-fit: cover; display: block; }
.placeholder { width: 100%; height: 100%; display: grid; place-items: center; color: #b8b3a5; }
</style>
