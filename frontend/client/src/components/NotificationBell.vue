<template>
  <el-popover placement="bottom-end" :width="330" trigger="click" popper-class="notify-pop">
    <template #reference>
      <button class="icon-btn" aria-label="消息通知">
        <AppIcon name="bell" :size="18" />
        <span v-if="unread > 0" class="dot"></span>
      </button>
    </template>

    <div class="head">
      <b>消息通知</b>
      <span class="link" @click="markAll">全部已读</span>
    </div>
    <div v-if="!items.length" class="empty-mini">暂时没有新消息</div>
    <div v-else class="list">
      <div v-for="item in items" :key="item.id" class="item" :class="{ unread: !item.is_read }" @click="open(item)">
        <div class="title">{{ item.title }}</div>
        <div class="content">{{ item.content }}</div>
        <div class="time">{{ fromNow(item.created_at) }}</div>
      </div>
    </div>
  </el-popover>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import http from '../utils/request'
import { fromNow } from '../utils/format'
import AppIcon from './AppIcon.vue'

const router = useRouter()
const unread = ref(0)
const items = ref([])
let timer = null

async function load() {
  try {
    const [count, list] = await Promise.all([
      http.get('/notifications/unread-count', { silent: true }),
      http.get('/notifications', { params: { size: 6 }, silent: true }),
    ])
    unread.value = count.count
    items.value = list.items
  } catch {
    /* 静默失败，不打扰用户 */
  }
}

async function open(item) {
  if (!item.is_read) {
    await http.post(`/notifications/${item.id}/read`, null, { silent: true })
    item.is_read = true
    unread.value = Math.max(0, unread.value - 1)
  }
  if (item.order_id) router.push(`/orders/${item.order_id}`)
}

async function markAll() {
  await http.post('/notifications/read-all')
  items.value = items.value.map((item) => ({ ...item, is_read: true }))
  unread.value = 0
}

onMounted(() => {
  load()
  timer = setInterval(load, 45000)
})
onBeforeUnmount(() => clearInterval(timer))
</script>

<style scoped>
.head { display: flex; justify-content: space-between; align-items: center; padding: 2px 4px 10px; font-size: 13px; }
.link { color: var(--brand); font-size: 12px; cursor: pointer; }
.list { max-height: 360px; overflow-y: auto; }
.item { padding: 10px 8px; border-radius: 10px; cursor: pointer; }
.item:hover { background: #f8f6ef; }
.item.unread { background: var(--brand-50); }
.item.unread:hover { background: #e3f0e9; }
.title { font-size: 13px; font-weight: 600; }
.content { font-size: 12px; color: var(--muted); margin-top: 3px; line-height: 1.5; }
.time { font-size: 11px; color: var(--muted-2); margin-top: 4px; }
.empty-mini { padding: 26px 0; text-align: center; color: var(--muted); font-size: 12px; }
</style>
