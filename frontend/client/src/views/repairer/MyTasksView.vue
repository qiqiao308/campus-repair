<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">我的任务</h2>
        <p class="section-sub">按状态查看分派给你的全部维修任务。</p>
      </div>
      <div class="search-inline">
        <AppIcon name="search" :size="14" />
        <input v-model="keyword" placeholder="搜索工单号 / 楼栋" @keyup.enter="reload" />
      </div>
    </div>

    <div class="card mt-20">
      <div class="tabs">
        <button v-for="tab in tabs" :key="tab.value" :class="{ active: status === tab.value }" @click="changeTab(tab.value)">
          {{ tab.label }}
        </button>
        <div class="grow"></div>
        <span class="small muted">共 {{ total }} 条</span>
      </div>

      <div v-if="loading" class="empty">加载中…</div>
      <EmptyState v-else-if="!orders.length" icon="wrench" title="没有符合条件的任务" text="换个状态筛选试试" />
      <table v-else class="data">
        <thead>
          <tr>
            <th>工单编号</th>
            <th>报修位置</th>
            <th>故障描述</th>
            <th>紧急程度</th>
            <th>提交时间</th>
            <th>状态</th>
            <th style="text-align: right">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="order in orders" :key="order.id">
            <td class="mono">{{ order.order_no }}</td>
            <td>
              <div class="cell-strong">{{ order.building }} {{ order.room }}</div>
              <div class="cell-sub">{{ order.floor }} 层</div>
            </td>
            <td style="max-width: 260px">{{ order.fault_description }}</td>
            <td>
              <span class="tag" :class="{ urgent: order.urgency === 'urgent' }">{{ order.urgency_label }}</span>
            </td>
            <td class="small muted">{{ formatDate(order.submit_time) }}</td>
            <td><StatusTag :status="order.status" /></td>
            <td style="text-align: right">
              <button class="btn btn-ghost btn-sm" @click="$router.push(`/orders/${order.id}`)">查看详情</button>
            </td>
          </tr>
        </tbody>
      </table>

      <div v-if="total > size" class="pager">
        <el-pagination layout="prev, pager, next" :current-page="page" :page-size="size" :total="total" background @current-change="onPage" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import http from '../../utils/request'
import { formatDate } from '../../utils/format'
import StatusTag from '../../components/StatusTag.vue'
import EmptyState from '../../components/EmptyState.vue'
import AppIcon from '../../components/AppIcon.vue'

const route = useRoute()
const tabs = [
  { label: '全部', value: '' },
  { label: '待接单', value: 'pending_accept' },
  { label: '维修中', value: 'processing' },
  { label: '待验收', value: 'pending_confirm' },
  { label: '已完成', value: 'completed' },
]
const status = ref('')
const keyword = ref(String(route.query.keyword || ''))
const orders = ref([])
const total = ref(0)
const page = ref(1)
const size = 10
const loading = ref(true)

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

function changeTab(value) {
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
    if (value !== undefined) {
      keyword.value = String(value)
      page.value = 1
      reload()
    }
  },
)

onMounted(reload)
</script>

<style scoped>
.search-inline { display: flex; align-items: center; gap: 6px; background: #fff; border: 1px solid var(--line); border-radius: 999px; padding: 0 12px; height: 38px; }
.search-inline input { border: 0; outline: 0; background: transparent; font-size: 12.5px; width: 200px; }
.tabs { display: flex; align-items: center; gap: 4px; padding-bottom: 12px; border-bottom: 1px solid var(--line-soft); margin-bottom: 6px; }
.tabs button { border: 0; background: transparent; font-size: 12.5px; color: var(--muted); padding: 6px 11px; border-radius: 8px; cursor: pointer; }
.tabs button.active { background: var(--brand-50); color: var(--brand-700); font-weight: 600; }
</style>
