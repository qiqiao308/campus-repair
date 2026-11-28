<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">消息通知</h2>
        <p class="section-sub">工单审核、派单、维修进度与授权申请都会在这里提醒你。</p>
      </div>
      <button class="btn btn-ghost btn-sm" @click="markAll">全部标记已读</button>
    </div>

    <div class="card mt-20">
      <div v-if="loading" class="empty">加载中…</div>
      <EmptyState v-else-if="!items.length" icon="bell" title="暂无通知" text="有新进展时会第一时间提醒你" />
      <div v-else class="notices">
        <div v-for="item in items" :key="item.id" class="notice-row" :class="{ unread: !item.is_read }" @click="open(item)">
          <div class="dot-wrap"><span class="dot" :class="{ on: !item.is_read }"></span></div>
          <div class="body">
            <div class="title">{{ item.title }}</div>
            <div class="content">{{ item.content }}</div>
            <div class="time">{{ formatDate(item.created_at) }}</div>
          </div>
          <span v-if="item.order_id" class="go"><AppIcon name="chevron" :size="14" /></span>
        </div>
      </div>
      <div v-if="total > size" class="pager">
        <el-pagination layout="prev, pager, next" :current-page="page" :page-size="size" :total="total" background @current-change="onPage" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import http from '../../utils/request'
import { formatDate } from '../../utils/format'
import AppIcon from '../../components/AppIcon.vue'
import EmptyState from '../../components/EmptyState.vue'

const router = useRouter()
const items = ref([])
const total = ref(0)
const page = ref(1)
const size = 12
const loading = ref(true)

async function load() {
  loading.value = true
  try {
    const data = await http.get('/notifications', { params: { page: page.value, size } })
    items.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

async function open(item) {
  if (!item.is_read) {
    await http.post(`/notifications/${item.id}/read`, null, { silent: true })
    item.is_read = true
  }
  if (item.order_id) router.push(`/orders/${item.order_id}`)
}

async function markAll() {
  await http.post('/notifications/read-all')
  items.value = items.value.map((item) => ({ ...item, is_read: true }))
}

function onPage(value) {
  page.value = value
  load()
}

onMounted(load)
</script>

<style scoped>
.notices { display: flex; flex-direction: column; }
.notice-row { display: flex; gap: 12px; padding: 15px 8px; border-bottom: 1px solid var(--line-soft); cursor: pointer; align-items: flex-start; border-radius: 10px; }
.notice-row:hover { background: #fbfaf5; }
.notice-row.unread { background: #f7fbf8; }
.dot-wrap { padding-top: 6px; }
.dot { width: 7px; height: 7px; border-radius: 50%; background: #ddd8ca; display: block; }
.dot.on { background: var(--brand); }
.body { flex: 1; }
.title { font-size: 13.5px; font-weight: 600; }
.content { font-size: 12.5px; color: var(--muted); margin-top: 3px; line-height: 1.6; }
.time { font-size: 11px; color: var(--muted-2); margin-top: 5px; }
.go { color: var(--muted-2); align-self: center; }
</style>
