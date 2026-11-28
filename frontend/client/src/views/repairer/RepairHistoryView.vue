<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">维修记录</h2>
        <p class="section-sub">已完成的维修工单与服务评价，可作为工作量与质量参考。</p>
      </div>
    </div>

    <div class="grid grid-3 mt-20">
      <StatCard label="累计完成" :value="total" icon="check" tone="green" hint="全部已完成工单" />
      <StatCard label="平均评分" :value="avgRating" icon="star" tone="amber" hint="学生验收评分" />
      <StatCard label="重开工单" :value="reopenCount" icon="alert" tone="red" hint="需要关注质量" />
    </div>

    <div class="card mt-16">
      <div class="card-head"><div class="card-title">完成记录</div></div>
      <div v-if="loading" class="empty">加载中…</div>
      <EmptyState v-else-if="!orders.length" icon="history" title="还没有完成记录" text="完成维修并经学生验收后会出现在这里" />
      <table v-else class="data">
        <thead>
          <tr>
            <th>工单编号</th>
            <th>报修位置</th>
            <th>故障分类</th>
            <th>完成时间</th>
            <th>耗时</th>
            <th>评价</th>
            <th style="text-align: right">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="order in orders" :key="order.id">
            <td class="mono">{{ order.order_no }}</td>
            <td class="cell-strong">{{ order.building }} {{ order.room }}</td>
            <td>{{ order.fault_category }}</td>
            <td class="small muted">{{ formatDate(order.finish_time) }}</td>
            <td class="small muted">{{ cost(order) }}</td>
            <td>
              <span class="stars">
                <span v-for="n in 5" :key="n" :class="{ on: n <= (order.rating || 0) }">★</span>
              </span>
            </td>
            <td style="text-align: right">
              <button class="btn btn-ghost btn-sm" @click="$router.push(`/orders/${order.id}`)">详情</button>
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
import { computed, onMounted, ref } from 'vue'
import http from '../../utils/request'
import { formatDate } from '../../utils/format'
import StatCard from '../../components/StatCard.vue'
import EmptyState from '../../components/EmptyState.vue'

const orders = ref([])
const total = ref(0)
const page = ref(1)
const size = 10
const loading = ref(true)

const avgRating = computed(() => {
  const rated = orders.value.filter((item) => item.rating)
  if (!rated.length) return '—'
  return (rated.reduce((sum, item) => sum + item.rating, 0) / rated.length).toFixed(1)
})
const reopenCount = computed(() => orders.value.filter((item) => item.reopen_count > 0).length)

function cost(order) {
  if (!order.submit_time || !order.finish_time) return '—'
  const hours = (new Date(order.finish_time) - new Date(order.submit_time)) / 3600000
  return hours < 1 ? `${Math.round(hours * 60)} 分钟` : `${hours.toFixed(1)} 小时`
}

async function load() {
  loading.value = true
  try {
    const data = await http.get('/repair-orders', { params: { status: 'completed', page: page.value, size } })
    orders.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

function onPage(value) {
  page.value = value
  load()
}

onMounted(load)
</script>

<style scoped>
.stars { color: #ddd8ca; font-size: 13px; }
.stars .on { color: #e3a24b; }
</style>
