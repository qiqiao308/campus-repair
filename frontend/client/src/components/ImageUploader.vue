<template>
  <div class="uploader">
    <div v-for="id in modelValue" :key="id" class="thumb">
      <AuthImage :id="id" />
      <button type="button" class="remove" @click="remove(id)">
        <AppIcon name="close" :size="12" />
      </button>
    </div>
    <button
      v-if="modelValue.length < limit"
      type="button"
      class="add"
      :disabled="uploading"
      @click="pick"
    >
      <AppIcon :name="uploading ? 'refresh' : 'imageplus'" :size="20" :class="{ spin: uploading }" />
      <span>{{ uploading ? '上传中' : '添加照片' }}</span>
    </button>
    <input ref="inputRef" type="file" accept="image/jpeg,image/png,image/webp" multiple hidden @change="onFiles" />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import http from '../utils/request'
import AuthImage from './AuthImage.vue'
import AppIcon from './AppIcon.vue'

const props = defineProps({
  modelValue: { type: Array, default: () => [] },
  limit: { type: Number, default: 6 },
})
const emit = defineEmits(['update:modelValue'])

const inputRef = ref(null)
const uploading = ref(false)

function pick() {
  inputRef.value?.click()
}

async function onFiles(event) {
  const files = Array.from(event.target.files || [])
  event.target.value = ''
  if (!files.length) return
  const remain = props.limit - props.modelValue.length
  for (const file of files.slice(0, remain)) {
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      ElMessage.warning('仅支持 JPG / PNG / WEBP 图片')
      continue
    }
    if (file.size > 5 * 1024 * 1024) {
      ElMessage.warning('单张图片不能超过 5MB')
      continue
    }
    uploading.value = true
    try {
      const form = new FormData()
      form.append('file', file)
      const data = await http.post('/files', form)
      emit('update:modelValue', [...props.modelValue, data.id])
    } catch {
      /* 错误已由拦截器提示 */
    } finally {
      uploading.value = false
    }
  }
}

function remove(id) {
  emit('update:modelValue', props.modelValue.filter((item) => item !== id))
}
</script>

<style scoped>
.uploader { display: flex; flex-wrap: wrap; gap: 10px; }
.thumb { width: 92px; height: 92px; position: relative; }
.thumb :deep(.auth-image) { border-radius: 12px; height: 92px; }
.remove {
  position: absolute; top: -6px; right: -6px; width: 20px; height: 20px;
  border-radius: 50%; border: 1px solid var(--line); background: #fff;
  display: grid; place-items: center; cursor: pointer; color: var(--muted);
}
.add {
  width: 92px; height: 92px; border-radius: 12px;
  border: 1px dashed #d8d3c5; background: #fbfaf5; color: var(--muted);
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px;
  font-size: 11.5px; cursor: pointer;
}
.add:hover { border-color: var(--brand); color: var(--brand); }
.spin { animation: spin 0.9s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
</style>
