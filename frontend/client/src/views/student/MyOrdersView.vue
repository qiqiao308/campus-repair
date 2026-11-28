<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">我的工单</h2>
        <p class="section-sub">共 {{ total }} 条报修记录，点击可查看处理进度与维修记录。</p>
      </div>
      <button class="btn btn-primary" @click="$router.push('/repair/create')">
        <AppIcon name="plus" :size="16" /> 新建报修
      </button>
    </div>

    <div class="card mt-20">
      <div class="tabs">
        <button
          v-for="tab in tabs"
          :key="tab.value"
          :class="{ active: status === tab.value }"
          @click="changeStatus(tab.value)"
        >
          {{ tab.label }}
          <span v-if="tab.value === ''" class="count">{{ total }}</span>
        </button>
        <div class="grow"></div>
        <div class="search-inline">
          <AppIcon name="search" :size="14" />
          <input v-model="keyword" placeholder="搜索工单号 / 楼栋 / 故障" @keyup.enter="reload" />
        </div>
      </div>

      <div v-if="loading" class="empty">加载中…</div>
      <EmptyState v-else-if="!orders.length" icon="clipboard" title="暂无工单" text="换个筛选条件试试，或提交一条新的报修" />
      <div v-else class="orders">
        <div v-for="order in orders" :key="order.id" class="order" @click="$router.push(`/orders/${order.id}`)">
          <div class="icon-tile" :class="toneOf(order)">
            <AppIcon :name="iconOf(order)" :size="21" />
          </div>
          <div class="body">
            <div class="line1">
              <b>{{ order.building }} {{ order.room }}</b>
              <span class="tag">{{ order.fault_category }}</span>
              <span v-if="order.urgency === 'urgent'" class="tag urgent">紧急</span>
              <span v-if="order.reopen_count" class="tag">重开 {{ order.reopen_count }} 次</span>
            </div>
            <div class="desc">{{ order.fault_description }}</div>
            <div class="meta">
              <span class="mono">{{ order.order_no }}</span>
              <span>提交于 {{ formatDate(order.submit_time) }}</span>
              <span v-if="order.staff_name">维修人员：{{ order.staff_name }}</span>
            </div>
          </div>
          <div class="right">
            <StatusTag :status="order.status" />
            <div class="progress"><i :style="{ width: `${order.progress}%` }" :class="barTone(order)"></i></div>
            <span class="pct">{{ order.progress }}%</span>
          </div>
        </div>
      </div>

      <div v-if="total > size" class="pager">
        <el-pagination
          layout="prev, pager, next"
          :current-page="page"
          :page-size="size"
          :total="total"
          background
          @current-change="onPage"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import http from '../../utils/request'
import { formatDate } from '../../utils/format'
import { CATEGORY_ICONS, statusMeta } from '../../utils/enums'
import StatusTag from '../../components/StatusTag.vue'
import EmptyState from '../../components/EmptyState.vue'
import AppIcon from '../../components/AppIcon.vue'

const route = useRoute()
const tabs = [
  { label: '全部', value: '' },
  { label: '待审核', value: 'pending_review' },
  { label: '维修中', value: 'processing' },
  { label: '待验收', value: 'pending_confirm' },
  { label: '已完成', value: 'completed' },
]
const status = ref('')
const orders = ref([])
const total = ref(0)
const page = ref(1)
const size = 8
const keyword = ref(String(route.query.keyword || ''))
const loading = ref(true)

function iconOf(order) {
  return CATEGORY_ICONS[order.fault_category] || 'wrench'
}
function toneOf(order) {
  const tone = statusMeta(order.status).tone
  return tone === 'amber' ? 'amber' : tone === 'blue' ? 'blue' : 'green'
}
function barTone(order) {
  const tone = statusMeta(order.status).tone
  return tone === 'amber' ? 'amber' : tone === 'blue' ? 'blue' : ''
}

async function reload() {
  loading.value = true
  try {
    const data = await http.get('/repair-orders', {
      params: { status: status.value || undefined, keyword: keyword.value || undefined, page: page.value, size },
    })
    orders.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

function changeStatus(value) {
  status.value = value
  page.value = 1
  reload()
}

function onPage(value) {
  page.value = value
  reload()
}

watch(
  () => route.query.keyword,
  (value) => {
    if (value !== undefined && value !== keyword.value) {
      keyword.value = String(value)
      page.value = 1
      reload()
    }
  },
)

onMounted(reload)
</script>

<style scoped>
.tabs { display: flex; align-items: center; gap: 6px; padding-bottom: 14px; border-bottom: 1px solid var(--line-soft); flex-wrap: wrap; }
.tabs > button {
  border: 0; background: transparent; color: var(--muted); font-size: 13px;
  padding: 7px 14px; border-radius: 9px; cursor: pointer; display: inline-flex; align-items: center; gap: 6px;
}
.tabs > button:hover { background: #f6f3eb; }
.tabs > button.active { background: var(--brand-50); color: var(--brand-700); font-weight: 600; }
.count { font-size: 11px; background: var(--brand-100); color: var(--brand-700); border-radius: 999px; padding: 1px 6px; }
.search-inline { display: flex; align-items: center; gap: 6px; background: #f7f5ee; border: 1px solid var(--line); border-radius: 999px; padding: 0 12px; height: 34px; }
.search-inline input { border: 0; outline: 0; background: transparent; font-size: 12.5px; width: 190px; }
.orders { display: flex; flex-direction: column; }
.order { display: flex; gap: 14px; padding: 16px 6px; border-bottom: 1px solid var(--line-soft); cursor: pointer; align-items: center; border-radius: 10px; }
.order:hover { background: #fbfaf5; }
.order:last-child { border-bottom: 0; }
.icon-tile { width: 46px; height: 46px; border-radius: 13px; display: grid; place-items: center; flex: 0 0 auto; }
.icon-tile.green { background: #e7f2ec; color: #1f7a5a; }
.icon-tile.amber { background: #fbf0df; color: #c07a25; }
.icon-tile.blue { background: #e9f0fa; color: #3f72b8; }
.body { flex: 1; min-width: 0; }
.line1 { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.line1 b { font-size: 14px; }
.desc { color: var(--muted); font-size: 12.5px; margin-top: 4px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.meta { display: flex; gap: 14px; font-size: 11.5px; color: var(--muted-2); margin-top: 6px; flex-wrap: wrap; }
.right { width: 140px; flex: 0 0 auto; text-align: right; }
.right .progress { margin-top: 10px; }
.pct { font-size: 10.5px; color: var(--muted); }
</style>
