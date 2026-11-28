<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">统计分析</h2>
        <p class="section-sub">工单量、故障构成、处理效率与维修人员工作量。</p>
      </div>
      <button class="btn btn-primary" :disabled="exporting" @click="exportCsv">
        <AppIcon name="download" :size="15" /> {{ exporting ? '导出中…' : '导出明细' }}
      </button>
    </div>

    <div class="grid grid-4 mt-20">
      <StatCard label="累计工单" :value="summary.total_orders" icon="clipboard" tone="green" :trend="summary.total_growth" />
      <StatCard label="待审核" :value="summary.pending_review" icon="clock" tone="amber" :trend="summary.pending_growth" />
      <StatCard label="处理中" :value="summary.processing" icon="wrench" tone="blue" :trend="summary.processing_growth" />
      <StatCard label="平均完成时长" :value="summary.avg_hours" suffix="小时" icon="history" tone="green" hint="近 30 天完成工单" />
    </div>

    <div class="grid two mt-16">
      <div class="card">
        <div class="card-head">
          <div class="card-title">工单趋势</div>
          <span class="small muted">近 7 日</span>
        </div>
        <ChartBox :option="trendOption" height="280px" />
      </div>
      <div class="card">
        <div class="card-head">
          <div class="card-title">故障类型排行</div>
          <span class="small muted">近 30 天</span>
        </div>
        <ChartBox :option="barOption" height="280px" />
      </div>
    </div>

    <div class="grid two mt-16">
      <div class="card">
        <div class="card-head"><div class="card-title">维修人员工作量</div></div>
        <table class="data">
          <thead>
            <tr><th>维修人员</th><th>完成</th><th>在办</th><th>评分</th><th style="text-align: right">负载</th></tr>
          </thead>
          <tbody>
            <tr v-for="staff in dashboard.staff_workload" :key="staff.staff_id">
              <td class="cell-strong">{{ staff.name }}</td>
              <td>{{ staff.done }}</td>
              <td>{{ staff.active }}</td>
              <td>{{ staff.rating }}</td>
              <td style="text-align: right">
                <div class="load"><i :style="{ width: `${Math.min(staff.active * 20, 100)}%` }"></i></div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="card">
        <div class="card-head"><div class="card-title">运行指标</div></div>
        <div class="metrics">
          <div class="metric"><label>用户总数</label><b>{{ summary.total_users }}</b><small>名学生账号</small></div>
          <div class="metric"><label>维修人员</label><b>{{ summary.total_staff }}</b><small>名在册师傅</small></div>
          <div class="metric"><label>未处理投诉</label><b :class="{ danger: summary.open_complaints > 0 }">{{ summary.open_complaints }}</b><small>条待跟进</small></div>
          <div class="metric"><label>处理中工单</label><b>{{ summary.processing }}</b><small>含待接单</small></div>
        </div>
        <div class="notice mt-16">数据每 60 秒缓存一次，导出报表为实时查询结果。</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import http from '../utils/request'
import StatCard from '../components/StatCard.vue'
import ChartBox from '../components/ChartBox.vue'
import AppIcon from '../components/AppIcon.vue'

const dashboard = ref({
  summary: { total_orders: 0, pending_review: 0, processing: 0, avg_hours: 0, total_users: 0, total_staff: 0, open_complaints: 0 },
  trend: [],
  fault_distribution: [],
  staff_workload: [],
})
const exporting = ref(false)
const summary = computed(() => dashboard.value.summary)

const trendOption = computed(() => ({
  grid: { left: 36, right: 18, top: 20, bottom: 28 },
  tooltip: { trigger: 'axis' },
  legend: { right: 0, top: 0, itemWidth: 10, itemHeight: 10, textStyle: { fontSize: 11, color: '#7d8b83' } },
  xAxis: {
    type: 'category', data: dashboard.value.trend.map((item) => item.label),
    axisLine: { lineStyle: { color: '#e9e4d8' } }, axisTick: { show: false },
    axisLabel: { color: '#8b978f', fontSize: 11 },
  },
  yAxis: { type: 'value', splitLine: { lineStyle: { color: '#f1ede3' } }, axisLabel: { color: '#a3aea7', fontSize: 11 } },
  series: [
    {
      name: '新增', type: 'bar', barWidth: 14,
      data: dashboard.value.trend.map((item) => item.new_orders),
      itemStyle: { color: '#7cc3a5', borderRadius: [4, 4, 0, 0] },
    },
    {
      name: '完成', type: 'line', smooth: true, symbol: 'circle', symbolSize: 6,
      data: dashboard.value.trend.map((item) => item.done_orders),
      lineStyle: { color: '#16573f', width: 2.4 }, itemStyle: { color: '#16573f' },
    },
  ],
}))

const barOption = computed(() => {
  const data = [...dashboard.value.fault_distribution].sort((a, b) => a.value - b.value)
  return {
    grid: { left: 88, right: 30, top: 14, bottom: 30 },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    xAxis: { type: 'value', splitLine: { lineStyle: { color: '#f1ede3' } }, axisLabel: { color: '#a3aea7', fontSize: 11, showMinLabel: true } },
    yAxis: {
      type: 'category', data: data.map((item) => item.name),
      axisLine: { show: false }, axisTick: { show: false },
      axisLabel: { color: '#5c6b63', fontSize: 11 },
    },
    series: [
      {
        type: 'bar', barWidth: 12,
        data: data.map((item) => item.value),
        itemStyle: { color: '#1f7a5a', borderRadius: [0, 6, 6, 0] },
        label: { show: true, position: 'right', fontSize: 11, color: '#7d8b83' },
      },
    ],
  }
})

async function load() {
  dashboard.value = await http.get('/statistics/dashboard')
}

async function exportCsv() {
  exporting.value = true
  try {
    const blob = await http.get('/statistics/export', { responseType: 'blob' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `报修工单明细-${new Date().toISOString().slice(0, 10)}.csv`
    link.click()
    URL.revokeObjectURL(url)
    ElMessage.success('已导出')
  } finally {
    exporting.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.two { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
.load { width: 80px; height: 7px; background: #f0eee5; border-radius: 999px; overflow: hidden; margin-left: auto; }
.load i { display: block; height: 100%; background: linear-gradient(90deg, #7cc3a5, #1f7a5a); border-radius: 999px; }
.metrics { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.metric { background: #fbfaf5; border-radius: 12px; padding: 14px; }
.metric label { font-size: 11.5px; color: var(--muted); }
.metric b { display: block; font-size: 26px; font-weight: 700; letter-spacing: -0.6px; margin-top: 2px; }
.metric b.danger { color: var(--red); }
.metric small { font-size: 11px; color: var(--muted-2); }
@media (max-width: 1100px) { .two { grid-template-columns: 1fr; } }
</style>
