<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">代客操作</h2>
        <p class="section-sub">你发起的代客申请、客户授权状态与执行结果。执行前系统会再次校验授权范围与有效期。</p>
      </div>
      <span class="pill green">共 {{ total }} 条申请</span>
    </div>

    <div class="notice mt-16">
      <AppIcon name="shield" :size="16" style="margin-top: 2px" />
      <div>代客操作不能绕过工单审核与派单流程；客户拒绝、撤销或授权过期后，执行将被系统拒绝并记录审计。</div>
    </div>

    <div class="grid grid-4 mt-16">
      <StatCard label="待客户授权" :value="counts.pending" icon="clock" tone="amber" hint="等待客户确认" />
      <StatCard label="已授权待执行" :value="counts.authorized" icon="shield" tone="green" hint="请尽快执行" />
      <StatCard label="已执行" :value="counts.executed" icon="check" tone="blue" hint="结果已通知客户" />
      <StatCard label="失败 / 过期" :value="counts.failed" icon="alert" tone="red" hint="需重新发起" />
    </div>

    <div class="card mt-16">
      <div class="card-head">
        <div class="tabs">
          <button v-for="tab in tabs" :key="tab.value" :class="{ active: status === tab.value }" @click="changeTab(tab.value)">
            {{ tab.label }}
          </button>
        </div>
        <button class="btn btn-ghost btn-sm" @click="load"><AppIcon name="refresh" :size="14" /> 刷新</button>
      </div>

      <div v-if="loading" class="empty">加载中…</div>
      <EmptyState v-else-if="!items.length" icon="shield" title="暂无代客申请" text="在客服工作台选择客户后可发起申请" />
      <table v-else class="data">
        <thead>
          <tr>
            <th>申请编号</th>
            <th>客户</th>
            <th>操作类型</th>
            <th>操作对象</th>
            <th>状态</th>
            <th>授权有效期</th>
            <th style="text-align: right">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in items" :key="item.id">
            <td class="mono">{{ item.request_no }}</td>
            <td>{{ item.customer_name }}</td>
            <td>{{ item.operation_label }}</td>
            <td>{{ item.target_title }}</td>
            <td><span class="pill" :class="statusMeta(item).tone">{{ statusMeta(item).label }}</span></td>
            <td class="small muted">{{ item.expires_at ? formatDate(item.expires_at) : '—' }}</td>
            <td style="text-align: right">
              <div class="row gap-6" style="justify-content: flex-end">
                <button class="btn btn-ghost btn-sm" @click="showDetail(item)">详情</button>
                <button v-if="item.can.execute" class="btn btn-primary btn-sm" :disabled="acting" @click="execute(item)">执行</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>

      <div v-if="total > size" class="pager">
        <el-pagination layout="prev, pager, next" :current-page="page" :page-size="size" :total="total" background @current-change="onPage" />
      </div>
    </div>

    <el-dialog v-model="detailVisible" title="代客操作详情" width="560px">
      <template v-if="current">
        <div class="detail-head">
          <span class="mono">{{ current.request_no }}</span>
          <span class="pill" :class="statusMeta(current).tone">{{ statusMeta(current).label }}</span>
        </div>
        <div class="kv"><label>操作类型</label><span>{{ current.operation_label }}</span></div>
        <div class="kv"><label>客户</label><span>{{ current.customer_name }}</span></div>
        <div class="kv"><label>操作对象</label><span>{{ current.target_title }}</span></div>
        <div class="kv"><label>申请原因</label><span>{{ current.reason }}</span></div>
        <div class="kv"><label>授权时间</label><span>{{ formatDate(current.authorized_at) }}</span></div>
        <div class="kv"><label>有效期至</label><span>{{ formatDate(current.expires_at) }}</span></div>
        <div class="kv"><label>执行时间</label><span>{{ formatDate(current.executed_at) }}</span></div>
        <div v-if="current.execution_result" class="kv"><label>执行结果</label><span>{{ current.execution_result }}</span></div>
        <div class="params-block">
          <label>操作参数</label>
          <div class="params">
            <div v-for="param in current.params_summary" :key="param.label" class="param">
              <label>{{ param.label }}</label>
              <span>{{ param.value }}</span>
            </div>
            <div v-if="!current.params_summary.length" class="small muted">无参数</div>
          </div>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../../utils/request'
import { formatDate } from '../../utils/format'
import { OPERATION_STATUS_META } from '../../utils/enums'
import StatCard from '../../components/StatCard.vue'
import EmptyState from '../../components/EmptyState.vue'
import AppIcon from '../../components/AppIcon.vue'

const tabs = [
  { label: '全部', value: '' },
  { label: '待授权', value: 'pending' },
  { label: '已授权', value: 'authorized' },
  { label: '已执行', value: 'executed' },
  { label: '异常', value: 'failed' },
]
const status = ref('')
const items = ref([])
const all = ref([])
const total = ref(0)
const page = ref(1)
const size = 10
const loading = ref(true)
const acting = ref(false)
const detailVisible = ref(false)
const current = ref(null)

const counts = computed(() => ({
  pending: all.value.filter((item) => item.status === 'pending').length,
  authorized: all.value.filter((item) => item.status === 'authorized').length,
  executed: all.value.filter((item) => item.status === 'executed').length,
  failed: all.value.filter((item) => ['failed', 'expired', 'rejected', 'revoked'].includes(item.status)).length,
}))

function statusMeta(item) {
  if (item.status === 'authorized' && item.expired) return OPERATION_STATUS_META.expired
  return OPERATION_STATUS_META[item.status] || { label: item.status, tone: 'gray' }
}

async function load() {
  loading.value = true
  try {
    const [pageData, allData] = await Promise.all([
      http.get('/operation-requests', { params: { status: status.value || undefined, page: page.value, size } }),
      http.get('/operation-requests', { params: { size: 100 } }),
    ])
    items.value = pageData.items
    total.value = pageData.total
    all.value = allData.items
  } finally {
    loading.value = false
  }
}

function changeTab(value) {
  status.value = value
  page.value = 1
  load()
}

function onPage(value) {
  page.value = value
  load()
}

function showDetail(item) {
  current.value = item
  detailVisible.value = true
}

async function execute(item) {
  try {
    await ElMessageBox.confirm(
      `将代 ${item.customer_name} 执行「${item.operation_label}」，系统会校验授权有效期与参数一致性。确定执行吗？`,
      '执行代客操作',
      { confirmButtonText: '执行', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  acting.value = true
  try {
    const data = await http.post(`/operation-requests/${item.id}/execute`)
    ElMessage.success(data.execution_result || '执行成功')
    await load()
  } finally {
    acting.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.tabs { display: flex; gap: 4px; flex-wrap: wrap; }
.tabs button { border: 0; background: transparent; font-size: 12.5px; color: var(--muted); padding: 6px 11px; border-radius: 8px; cursor: pointer; }
.tabs button.active { background: var(--brand-50); color: var(--brand-700); font-weight: 600; }
.detail-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; }
.kv { display: flex; gap: 12px; font-size: 12.5px; padding: 5px 0; }
.kv label { color: var(--muted); width: 80px; flex: 0 0 auto; }
.params-block { margin-top: 12px; padding-top: 12px; border-top: 1px dashed var(--line); }
.params-block > label { font-size: 12px; color: var(--muted); }
.params { display: grid; grid-template-columns: 1fr 1fr; gap: 8px 14px; margin-top: 8px; }
.param label { display: block; font-size: 10.5px; color: var(--muted); }
.param span { font-size: 12.5px; }
</style>
