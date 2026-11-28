<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">授权管理</h2>
        <p class="section-sub">客服只能在你明确授权后执行指定操作，授权与本次操作绑定，且 30 分钟内有效。</p>
      </div>
      <span class="pill amber">{{ pending.length }} 项待确认</span>
    </div>

    <div class="notice mt-16">
      <AppIcon name="shield" :size="16" style="margin-top: 2px" />
      <div>
        授权仅对当次操作有效，执行后立即失效。你可以随时拒绝或撤销授权；如遇可疑申请，请联系管理员核实客服身份。
      </div>
    </div>

    <div v-if="pending.length" class="list mt-16">
      <div v-for="item in pending" :key="item.id" class="request card">
        <div class="req-head">
          <div class="row gap-10">
            <div class="avatar light">{{ item.operator_name.slice(-2) }}</div>
            <div>
              <b>{{ item.operator_name }} <span class="small muted">发起代客操作申请</span></b>
              <div class="small muted mt-4">{{ item.request_no }} · {{ formatDate(item.created_at) }}</div>
            </div>
          </div>
          <span class="pill amber">待你授权</span>
        </div>

        <div class="req-body">
          <div class="op-label">{{ item.operation_label }}</div>
          <div class="op-target">操作对象：{{ item.target_title }}</div>
          <div class="params">
            <div v-for="param in item.params_summary" :key="param.label" class="param">
              <label>{{ param.label }}</label>
              <span>{{ param.value }}</span>
            </div>
          </div>
          <div class="reason"><label>申请原因</label>{{ item.reason }}</div>
        </div>

        <div class="req-foot">
          <div class="small muted">同意后请在有效期内等待客服执行，执行结果会通知你。</div>
          <div class="row gap-8">
            <button class="btn btn-ghost btn-sm" :disabled="acting" @click="reject(item)">拒绝</button>
            <button class="btn btn-primary btn-sm" :disabled="acting" @click="authorize(item)">同意授权</button>
          </div>
        </div>
      </div>
    </div>

    <div class="card mt-16">
      <div class="card-head">
        <div class="card-title">授权记录</div>
        <div class="tabs">
          <button v-for="tab in tabs" :key="tab.value" :class="{ active: status === tab.value }" @click="changeTab(tab.value)">
            {{ tab.label }}
          </button>
        </div>
      </div>

      <div v-if="loading" class="empty">加载中…</div>
      <EmptyState v-else-if="!history.length" icon="shield" title="暂无授权记录" text="客服发起代操作申请后会出现在这里" />
      <table v-else class="data">
        <thead>
          <tr>
            <th>申请编号</th>
            <th>操作类型</th>
            <th>操作对象</th>
            <th>客服</th>
            <th>状态</th>
            <th>授权时间</th>
            <th style="text-align: right">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in history" :key="item.id">
            <td class="mono">{{ item.request_no }}</td>
            <td>{{ item.operation_label }}</td>
            <td>{{ item.target_title }}</td>
            <td>{{ item.operator_name }}</td>
            <td><span class="pill" :class="statusMeta(item).tone">{{ statusMeta(item).label }}</span></td>
            <td class="small muted">{{ item.authorized_at ? formatDate(item.authorized_at) : '—' }}</td>
            <td style="text-align: right">
              <button v-if="item.can.revoke" class="btn btn-ghost btn-sm" @click="revoke(item)">撤销授权</button>
              <span v-else class="small muted">—</span>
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
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../../utils/request'
import { formatDate } from '../../utils/format'
import { OPERATION_STATUS_META } from '../../utils/enums'
import AppIcon from '../../components/AppIcon.vue'
import EmptyState from '../../components/EmptyState.vue'

const tabs = [
  { label: '全部记录', value: '' },
  { label: '已执行', value: 'executed' },
  { label: '已拒绝', value: 'rejected' },
  { label: '已过期', value: 'expired' },
]
const pending = ref([])
const history = ref([])
const status = ref('')
const page = ref(1)
const size = 8
const total = ref(0)
const loading = ref(true)
const acting = ref(false)

function statusMeta(item) {
  if (item.status === 'authorized' && item.expired) return OPERATION_STATUS_META.expired
  return OPERATION_STATUS_META[item.status] || { label: item.status, tone: 'gray' }
}

async function loadAll() {
  loading.value = true
  try {
    const [pendingData, historyData] = await Promise.all([
      http.get('/operation-requests', { params: { status: 'pending', size: 20 } }),
      http.get('/operation-requests', { params: { status: status.value || undefined, page: page.value, size } }),
    ])
    pending.value = pendingData.items
    history.value = historyData.items
    total.value = historyData.total
  } finally {
    loading.value = false
  }
}

function changeTab(value) {
  status.value = value
  page.value = 1
  loadAll()
}

function onPage(value) {
  page.value = value
  loadAll()
}

async function authorize(item) {
  try {
    await ElMessageBox.confirm(
      `确认授权 ${item.operator_name} 为你执行「${item.operation_label}」？授权 30 分钟内有效且仅可使用一次。`,
      '确认授权',
      { confirmButtonText: '同意授权', cancelButtonText: '再想想' },
    )
  } catch {
    return
  }
  acting.value = true
  try {
    await http.post(`/operation-requests/${item.id}/authorize`)
    ElMessage.success('已授权，客服将很快执行')
    await loadAll()
  } finally {
    acting.value = false
  }
}

async function reject(item) {
  try {
    const { value } = await ElMessageBox.prompt('可以说明拒绝原因，便于客服调整服务方式。', '拒绝授权', {
      confirmButtonText: '拒绝',
      cancelButtonText: '取消',
      inputPlaceholder: '选填',
    })
    await http.post(`/operation-requests/${item.id}/reject`, { remark: value || null })
    ElMessage.success('已拒绝该申请')
    await loadAll()
  } catch {
    /* 取消 */
  }
}

async function revoke(item) {
  try {
    await ElMessageBox.confirm('撤销后客服将无法执行该操作，确定撤销吗？', '撤销授权', { type: 'warning' })
  } catch {
    return
  }
  await http.post(`/operation-requests/${item.id}/revoke`)
  ElMessage.success('授权已撤销')
  await loadAll()
}

onMounted(loadAll)
</script>

<style scoped>
.list { display: flex; flex-direction: column; gap: 14px; }
.request { padding: 18px 20px; }
.req-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; }
.req-body { margin-top: 14px; padding: 14px; border-radius: 12px; background: #fbfaf5; border: 1px solid var(--line-soft); }
.op-label { font-size: 15px; font-weight: 700; }
.op-target { font-size: 12.5px; color: var(--muted); margin-top: 4px; }
.params { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px 14px; margin-top: 12px; }
.param label { display: block; font-size: 10.5px; color: var(--muted); margin-bottom: 2px; }
.param span { font-size: 12.5px; }
.reason { margin-top: 12px; font-size: 12.5px; color: var(--ink-2); line-height: 1.6; }
.reason label { font-size: 10.5px; color: var(--muted); margin-right: 8px; }
.req-foot { display: flex; justify-content: space-between; align-items: center; margin-top: 14px; gap: 12px; flex-wrap: wrap; }
.tabs { display: flex; gap: 4px; }
.tabs button { border: 0; background: transparent; font-size: 12.5px; color: var(--muted); padding: 6px 10px; border-radius: 8px; cursor: pointer; }
.tabs button.active { background: var(--brand-50); color: var(--brand-700); font-weight: 600; }
@media (max-width: 860px) { .params { grid-template-columns: 1fr; } }
</style>
