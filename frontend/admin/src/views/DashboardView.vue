<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">校园设施运行概况</h2>
        <p class="section-sub">系统整体运行平稳，工单处理效率{{ summary.avg_hours ? '良好' : '持续提升中' }}。</p>
      </div>
      <button class="btn btn-primary" :disabled="exporting" @click="exportReport">
        <AppIcon name="download" :size="15" /> {{ exporting ? '导出中…' : '导出报表' }}
      </button>
    </div>

    <div class="grid grid-4 mt-20">
      <StatCard label="累计工单" :value="summary.total_orders" icon="clipboard" tone="green" :trend="summary.total_growth">
        <svg class="spark" viewBox="0 0 92 34" preserveAspectRatio="none">
          <polyline :points="sparkPoints" fill="none" stroke="#2f9b73" stroke-width="2" stroke-linecap="round" />
        </svg>
      </StatCard>
      <StatCard label="待审核" :value="summary.pending_review" icon="clock" tone="amber" :trend="summary.pending_growth">
        <svg class="spark" viewBox="0 0 92 34" preserveAspectRatio="none">
          <polyline :points="sparkPointsAlt" fill="none" stroke="#d98a35" stroke-width="2" stroke-linecap="round" />
        </svg>
      </StatCard>
      <StatCard label="处理中" :value="summary.processing" icon="wrench" tone="blue" :trend="summary.processing_growth">
        <svg class="spark" viewBox="0 0 92 34" preserveAspectRatio="none">
          <polyline :points="sparkPoints" fill="none" stroke="#3f72b8" stroke-width="2" stroke-linecap="round" />
        </svg>
      </StatCard>
      <StatCard label="平均完成时长" :value="summary.avg_hours" suffix="小时" icon="history" tone="green" :trend="summary.avg_hours_growth">
        <div class="mini-metrics">
          <span>用户 {{ summary.total_users }}</span>
          <span>师傅 {{ summary.total_staff }}</span>
        </div>
      </StatCard>
    </div>

    <div class="grid dash-main mt-16">
      <div class="card">
        <div class="card-head">
          <div>
            <div class="card-title">近 7 日工单趋势</div>
            <div class="legend">
              <span><i class="dot green"></i>新增工单</span>
              <span><i class="dot light"></i>完成工单</span>
            </div>
          </div>
          <div class="range">
            <button class="active">近 7 日</button>
            <button @click="switchRange">近 30 日</button>
          </div>
        </div>
        <ChartBox :option="trendOption" height="248px" />
      </div>

      <div class="card">
        <div class="card-head">
          <div class="card-title">故障类型分布</div>
          <span class="small muted">近 30 天</span>
        </div>
        <ChartBox :option="donutOption" height="248px" />
      </div>
    </div>

    <div class="grid dash-bottom mt-16">
      <div class="card">
        <div class="card-head">
          <div class="card-title">待审核工单</div>
          <router-link to="/review" class="more">查看全部 <AppIcon name="chevron" :size="13" /></router-link>
        </div>
        <div class="table-scroll">
        <table class="data">
          <thead>
            <tr>
              <th>工单编号</th>
              <th>维修位置</th>
              <th>故障类型</th>
              <th>报修人</th>
              <th>提交时间</th>
              <th>紧急程度</th>
              <th style="text-align: right">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="order in dashboard.pending_orders" :key="order.id">
              <td class="mono">{{ order.order_no }}</td>
              <td class="cell-strong">{{ order.building }} {{ order.room }}</td>
              <td>{{ order.fault_category }}</td>
              <td>{{ order.reporter_name }}</td>
              <td class="small muted">{{ formatShort(order.submit_time) }}</td>
              <td>
                <span class="tag" :class="{ urgent: order.urgency === 'urgent' }">{{ order.urgency_label }}</span>
              </td>
              <td style="text-align: right">
                <div class="row gap-6" style="justify-content: flex-end">
                  <button class="btn btn-ghost btn-sm" @click="goReview(order)">审核</button>
                  <button class="btn btn-soft btn-sm" @click="goReview(order)">派单</button>
                </div>
              </td>
            </tr>
            <tr v-if="!dashboard.pending_orders.length">
              <td colspan="7" class="empty">暂无待审核工单</td>
            </tr>
          </tbody>
        </table>
        </div>
      </div>

      <div class="right-col">
        <div class="card">
          <div class="card-head">
            <div class="card-title">维修人员工作量</div>
            <span class="tag">本月</span>
          </div>
          <div class="workload">
            <div v-for="staff in dashboard.staff_workload" :key="staff.staff_id" class="wl">
              <span class="name">{{ staff.name }}</span>
              <div class="bar"><i :style="{ width: `${barWidth(staff.done)}%` }"></i></div>
              <span class="value">{{ staff.done }}</span>
            </div>
            <div v-if="!dashboard.staff_workload.length" class="small muted">暂无工作量数据</div>
          </div>
        </div>

        <div class="card mt-16">
          <div class="card-head">
            <div class="card-title">代客授权提醒</div>
            <router-link to="/support-ops" class="more">全部</router-link>
          </div>
          <div v-if="!dashboard.pending_operations.length" class="small muted">暂无待处理的代客申请</div>
          <div v-for="item in dashboard.pending_operations" :key="item.id" class="reminder">
            <div class="r-head">
              <span class="pill" :class="item.status === 'pending' ? 'amber' : 'green'">{{ item.status_label }}</span>
              <span class="small muted">{{ item.request_no }}</span>
            </div>
            <div class="r-body">
              <b>{{ item.operator_name }}</b> 申请为 <b>{{ item.customer_name }}</b> 执行「{{ item.operation_label }}」
            </div>
            <div class="small muted">对象：{{ item.target_title }}</div>
          </div>
        </div>

        <div class="card mt-16">
          <div class="card-head">
            <div class="card-title">审计日志异常</div>
            <router-link to="/logs" class="more">查看</router-link>
          </div>
          <div v-if="!dashboard.audit_alerts.length" class="small muted">近期没有异常审计记录</div>
          <div v-for="alert in dashboard.audit_alerts" :key="alert.id" class="alert-item">
            <div class="a-title">{{ alert.title }}</div>
            <div class="small muted">{{ alert.content }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import http from '../utils/request'
import { formatDate, formatShort } from '../utils/format'
import StatCard from '../components/StatCard.vue'
import ChartBox from '../components/ChartBox.vue'
import AppIcon from '../components/AppIcon.vue'

const router = useRouter()
const dashboard = ref({
  summary: { total_orders: 0, pending_review: 0, processing: 0, avg_hours: 0 },
  trend: [],
  fault_distribution: [],
  staff_workload: [],
  pending_orders: [],
  pending_operations: [],
  audit_alerts: [],
})
const exporting = ref(false)

const summary = computed(() => dashboard.value.summary)

function sparkPointsFor(values, height = 30) {
  if (!values.length) return ''
  const max = Math.max(...values, 1)
  const step = 92 / Math.max(values.length - 1, 1)
  return values
    .map((value, index) => `${(index * step).toFixed(1)},${(height - (value / max) * (height - 4)).toFixed(1)}`)
    .join(' ')
}

const sparkPoints = computed(() => sparkPointsFor(dashboard.value.trend.map((item) => item.new_orders)))
const sparkPointsAlt = computed(() => sparkPointsFor(dashboard.value.trend.map((item) => item.done_orders)))

const trendOption = computed(() => ({
  grid: { left: 34, right: 16, top: 18, bottom: 26 },
  tooltip: { trigger: 'axis', borderWidth: 0, backgroundColor: 'rgba(22,36,29,.9)', textStyle: { color: '#fff', fontSize: 12 } },
  xAxis: {
    type: 'category',
    data: dashboard.value.trend.map((item) => item.label),
    axisLine: { lineStyle: { color: '#e9e4d8' } },
    axisTick: { show: false },
    axisLabel: { color: '#8b978f', fontSize: 11 },
  },
  yAxis: {
    type: 'value',
    splitLine: { lineStyle: { color: '#f1ede3' } },
    axisLabel: { color: '#a3aea7', fontSize: 11 },
  },
  series: [
    {
      name: '新增工单',
      type: 'line',
      smooth: true,
      symbol: 'circle',
      symbolSize: 6,
      data: dashboard.value.trend.map((item) => item.new_orders),
      lineStyle: { width: 2.6, color: '#1f7a5a' },
      itemStyle: { color: '#1f7a5a', borderColor: '#fff', borderWidth: 2 },
      areaStyle: {
        color: {
          type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [{ offset: 0, color: 'rgba(47,155,115,.22)' }, { offset: 1, color: 'rgba(47,155,115,0)' }],
        },
      },
    },
    {
      name: '完成工单',
      type: 'line',
      smooth: true,
      symbol: 'circle',
      symbolSize: 5,
      data: dashboard.value.trend.map((item) => item.done_orders),
      lineStyle: { width: 2, color: '#8fcbb2', type: 'dashed' },
      itemStyle: { color: '#8fcbb2' },
    },
  ],
}))

const donutOption = computed(() => {
  const data = dashboard.value.fault_distribution
  const palette = ['#16573f', '#2f9b73', '#7cc3a5', '#e3a24b', '#d9c48f', '#5a8fd6', '#c9d6cd', '#8b978f']
  const total = data.reduce((sum, item) => sum + item.value, 0)
  return {
    color: palette,
    tooltip: { trigger: 'item', formatter: '{b}：{c} 单（{d}%）' },
    legend: {
      orient: 'vertical', right: 4, top: 'center', itemWidth: 8, itemHeight: 8, itemGap: 10,
      textStyle: { color: '#5c6b63', fontSize: 11.5 },
      formatter: (name) => {
        const item = data.find((entry) => entry.name === name)
        return `${name}  ${item ? item.value : 0}`
      },
    },
    series: [
      {
        type: 'pie',
        radius: ['56%', '78%'],
        center: ['34%', '50%'],
        avoidLabelOverlap: true,
        itemStyle: { borderColor: '#fffdf9', borderWidth: 3 },
        label: {
          show: true, position: 'center',
          formatter: `{a|总计}\n{b|${total}}`,
          rich: { a: { fontSize: 11, color: '#8b978f', lineHeight: 18 }, b: { fontSize: 22, fontWeight: 700, color: '#16241d' } },
        },
        emphasis: { scale: false },
        data: data.map((item) => ({ name: item.name, value: item.value })),
      },
    ],
  }
})

function barWidth(done) {
  const max = Math.max(...dashboard.value.staff_workload.map((item) => item.done), 1)
  return Math.round((done / max) * 100)
}

function goReview(order) {
  router.push({ path: '/review', query: { focus: order.id } })
}

function switchRange() {
  ElMessage.info('演示数据按近 7 日聚合，可在统计分析页查看完整数据')
}

async function load() {
  dashboard.value = await http.get('/statistics/dashboard')
}

async function exportReport() {
  exporting.value = true
  try {
    const blob = await http.get('/statistics/export', { responseType: 'blob' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `校园报修工单-${new Date().toISOString().slice(0, 10)}.csv`
    link.click()
    URL.revokeObjectURL(url)
    ElMessage.success('报表已导出')
  } finally {
    exporting.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.spark { width: 92px; height: 34px; margin-left: auto; opacity: 0.9; }
.mini-metrics { margin-left: auto; display: flex; flex-direction: column; gap: 2px; font-size: 11px; color: var(--muted); }
.dash-main { grid-template-columns: minmax(0, 1.7fr) minmax(0, 1fr); }
.legend { display: flex; gap: 14px; margin-top: 8px; font-size: 11.5px; color: var(--muted); }
.legend .dot { display: inline-block; width: 7px; height: 7px; border-radius: 50%; margin-right: 5px; }
.dot.green { background: #1f7a5a; }
.dot.light { background: #8fcbb2; }
.range { display: inline-flex; background: #f4f1e9; border-radius: 9px; padding: 3px; }
.range button { border: 0; background: transparent; font-size: 11.5px; color: var(--muted); padding: 5px 11px; border-radius: 7px; cursor: pointer; }
.range button.active { background: #fff; color: var(--brand-700); font-weight: 600; box-shadow: var(--shadow-sm); }
.dash-bottom { grid-template-columns: minmax(0, 1.9fr) minmax(0, 1fr); }
.right-col { display: flex; flex-direction: column; }
.more { font-size: 12px; color: var(--muted); display: inline-flex; align-items: center; gap: 2px; }
.workload { display: flex; flex-direction: column; gap: 11px; }
.wl { display: flex; align-items: center; gap: 10px; }
.wl .name { width: 52px; font-size: 12.5px; color: var(--ink-2); }
.wl .bar { flex: 1; height: 8px; border-radius: 999px; background: #f0eee5; overflow: hidden; }
.wl .bar i { display: block; height: 100%; border-radius: 999px; background: linear-gradient(90deg, #7cc3a5, #1f7a5a); }
.wl .value { width: 26px; text-align: right; font-size: 12px; font-weight: 600; color: var(--brand-700); }
.reminder { padding: 10px 0; border-bottom: 1px dashed var(--line); }
.reminder:last-child { border-bottom: 0; }
.r-head { display: flex; align-items: center; gap: 8px; margin-bottom: 5px; }
.r-body { font-size: 12px; color: var(--ink-2); line-height: 1.6; }
.alert-item { padding: 9px 0; border-bottom: 1px dashed var(--line); }
.alert-item:last-child { border-bottom: 0; }
.a-title { font-size: 12px; font-weight: 600; color: var(--red); margin-bottom: 2px; }
table.data td, table.data th { white-space: nowrap; padding-left: 9px; padding-right: 9px; }
.table-scroll { overflow-x: auto; }
.table-scroll .btn-sm { padding: 0 9px; }
@media (max-width: 1200px) {
  .dash-main, .dash-bottom { grid-template-columns: 1fr; }
}
</style>
