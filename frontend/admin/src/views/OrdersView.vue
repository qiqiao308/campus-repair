<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">工单管理</h2>
        <p class="section-sub">全部报修工单的检索与详情查看，可按状态、分类、时间筛选。</p>
      </div>
      <div class="row gap-8">
        <button class="btn btn-ghost" @click="load"><AppIcon name="refresh" :size="15" /> 刷新</button>
      </div>
    </div>

    <div class="card mt-20">
      <div class="filter-bar">
        <el-input v-model="filters.keyword" placeholder="工单号 / 楼栋 / 故障描述" clearable style="width: 240px" @keyup.enter="search" />
        <el-select v-model="filters.status" placeholder="全部状态" clearable style="width: 140px" @change="search">
          <el-option v-for="item in statuses" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
        <el-select v-model="filters.category" placeholder="全部故障" clearable style="width: 140px" @change="search">
          <el-option v-for="item in categories" :key="item" :label="item" :value="item" />
        </el-select>
        <el-select v-model="filters.urgency" placeholder="紧急程度" clearable style="width: 120px" @change="search">
          <el-option label="一般" value="low" />
          <el-option label="较急" value="normal" />
          <el-option label="紧急" value="urgent" />
        </el-select>
        <button class="btn btn-primary btn-sm" @click="search">查询</button>
        <button class="btn btn-ghost btn-sm" @click="reset">重置</button>
        <span class="small muted">共 {{ total }} 条</span>
      </div>

      <div v-if="loading" class="empty">加载中…</div>
      <EmptyState v-else-if="!items.length" icon="clipboard" title="没有符合条件的工单" text="调整筛选条件后重试" />
      <table v-else class="data mt-12">
        <thead>
          <tr>
            <th>工单编号</th>
            <th>报修位置</th>
            <th>故障类型</th>
            <th>报修人</th>
            <th>维修人员</th>
            <th>提交时间</th>
            <th>状态</th>
            <th style="text-align: right">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="order in items" :key="order.id">
            <td class="mono">{{ order.order_no }}</td>
            <td>
              <div class="cell-strong">{{ order.building }} {{ order.room }}</div>
              <div class="cell-sub">{{ order.floor }} 层</div>
            </td>
            <td>{{ order.fault_category }}</td>
            <td>{{ order.reporter_name }}</td>
            <td>{{ order.staff_name || '—' }}</td>
            <td class="small muted">{{ formatDate(order.submit_time) }}</td>
            <td><StatusTag :status="order.status" /></td>
            <td style="text-align: right">
              <button class="btn btn-ghost btn-sm" @click="openDetail(order)">详情</button>
            </td>
          </tr>
        </tbody>
      </table>

      <div v-if="total > size" class="pager">
        <el-pagination layout="total, prev, pager, next" :current-page="page" :page-size="size" :total="total" background @current-change="onPage" />
      </div>
    </div>

    <el-drawer v-model="drawer" size="520px" :title="detail?.order_no || '工单详情'">
      <template v-if="detail">
        <div class="row gap-8 wrap">
          <StatusTag :status="detail.status" />
          <span class="tag" :class="{ urgent: detail.urgency === 'urgent' }">{{ detail.urgency_label }}</span>
          <span class="tag">{{ detail.source === 'agent' ? '智能客服' : detail.source === 'support' ? '客服代提交' : '自主提交' }}</span>
        </div>
        <h3 class="d-title">{{ detail.building }} {{ detail.floor }}层 {{ detail.room }}</h3>
        <p class="d-desc">{{ detail.fault_description }}</p>

        <div class="d-grid">
          <div><label>报修人</label><b>{{ detail.user?.real_name }}</b></div>
          <div><label>联系电话</label><b class="mono">{{ detail.user?.phone || '—' }}</b></div>
          <div><label>维修人员</label><b>{{ detail.staff?.real_name || '未指派' }}</b></div>
          <div><label>故障分类</label><b>{{ detail.fault_category }}</b></div>
          <div><label>提交时间</label><b>{{ formatDate(detail.submit_time) }}</b></div>
          <div><label>完成时间</label><b>{{ formatDate(detail.finish_time) }}</b></div>
        </div>

        <div v-if="detail.images?.length" class="d-images">
          <div v-for="id in detail.images" :key="id" class="d-image"><AuthImage :id="id" /></div>
        </div>

        <div class="d-section">
          <div class="d-section-title">维修记录</div>
          <div v-if="!detail.records.length" class="small muted">暂无记录</div>
          <div v-for="record in detail.records" :key="record.id" class="d-record">
            <div class="small muted">{{ record.staff_name }} · {{ formatDate(record.created_at) }}</div>
            <div>{{ record.content }}</div>
          </div>
        </div>

        <div class="d-section">
          <div class="d-section-title">流转记录</div>
          <OrderTimeline :logs="detail.logs" />
        </div>

        <div v-if="detail.can.review || detail.can.dispatch" class="d-actions">
          <button v-if="detail.can.review" class="btn btn-primary btn-sm" @click="$router.push({ path: '/review', query: { focus: detail.id } }); drawer = false">去审核</button>
          <button v-if="detail.can.dispatch" class="btn btn-soft btn-sm" @click="$router.push({ path: '/review', query: { focus: detail.id } }); drawer = false">去派单</button>
        </div>
      </template>
    </el-drawer>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import http from '../utils/request'
import { formatDate } from '../utils/format'
import StatusTag from '../components/StatusTag.vue'
import EmptyState from '../components/EmptyState.vue'
import OrderTimeline from '../components/OrderTimeline.vue'
import AuthImage from '../components/AuthImage.vue'
import AppIcon from '../components/AppIcon.vue'

const route = useRoute()
const filters = reactive({
  keyword: String(route.query.keyword || ''),
  status: '',
  category: '',
  urgency: '',
})
const statuses = [
  { label: '待审核', value: 'pending_review' },
  { label: '待派单', value: 'pending_dispatch' },
  { label: '待接单', value: 'pending_accept' },
  { label: '维修中', value: 'processing' },
  { label: '待验收', value: 'pending_confirm' },
  { label: '已完成', value: 'completed' },
  { label: '已驳回', value: 'rejected' },
  { label: '已取消', value: 'cancelled' },
]
const categories = ['照明故障', '供水故障', '门窗故障', '电器故障', '网络故障', '空调故障', '课桌椅故障', '其他设施故障']
const items = ref([])
const total = ref(0)
const page = ref(1)
const size = 10
const loading = ref(true)
const drawer = ref(false)
const detail = ref(null)

async function load() {
  loading.value = true
  try {
    const data = await http.get('/repair-orders', {
      params: {
        keyword: filters.keyword || undefined,
        status: filters.status || undefined,
        category: filters.category || undefined,
        urgency: filters.urgency || undefined,
        page: page.value,
        size,
      },
    })
    items.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  load()
}

function reset() {
  Object.assign(filters, { keyword: '', status: '', category: '', urgency: '' })
  search()
}

function onPage(value) {
  page.value = value
  load()
}

async function openDetail(order) {
  detail.value = await http.get(`/repair-orders/${order.id}`)
  drawer.value = true
}

onMounted(load)
</script>

<style scoped>
.d-title { font-size: 18px; margin-top: 12px; }
.d-desc { font-size: 13px; color: var(--ink-2); line-height: 1.7; margin-top: 8px; white-space: pre-wrap; }
.d-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px 16px; margin-top: 18px; padding: 14px; background: #fbfaf5; border-radius: 12px; }
.d-grid label { display: block; font-size: 10.5px; color: var(--muted); margin-bottom: 2px; }
.d-grid b { font-size: 12.5px; }
.d-images { display: flex; gap: 8px; margin-top: 14px; flex-wrap: wrap; }
.d-image { width: 100px; height: 100px; }
.d-image :deep(.auth-image) { height: 100px; }
.d-section { margin-top: 20px; }
.d-section-title { font-size: 13px; font-weight: 700; margin-bottom: 10px; }
.d-record { padding: 10px; border-radius: 10px; background: #fbfaf5; margin-bottom: 8px; font-size: 12.5px; line-height: 1.6; }
.d-actions { display: flex; gap: 8px; margin-top: 20px; }
</style>
