<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">操作日志</h2>
        <p class="section-sub">业务流转与代客操作全过程留痕，便于追溯与责任审计。</p>
      </div>
      <button class="btn btn-ghost" @click="load"><AppIcon name="refresh" :size="15" /> 刷新</button>
    </div>

    <div class="card mt-20">
      <div class="tabs">
        <button :class="{ active: tab === 'order' }" @click="switchTab('order')">业务操作日志</button>
        <button :class="{ active: tab === 'audit' }" @click="switchTab('audit')">代客操作审计</button>
        <div class="grow"></div>
        <el-select v-if="tab === 'order'" v-model="action" placeholder="全部动作" clearable size="small" style="width: 150px" @change="loadOrders">
          <el-option v-for="item in actions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
        <span class="small muted">共 {{ tab === 'order' ? total : auditTotal }} 条</span>
      </div>

      <div v-if="loading" class="empty">加载中…</div>

      <template v-else-if="tab === 'order'">
        <EmptyState v-if="!logs.length" icon="history" title="暂无业务日志" />
        <table v-else class="data mt-8">
          <thead>
            <tr>
              <th>时间</th>
              <th>工单编号</th>
              <th>操作</th>
              <th>操作人</th>
              <th>状态变化</th>
              <th>备注</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="log in logs" :key="log.id">
              <td class="small muted">{{ formatDate(log.created_at) }}</td>
              <td class="mono">{{ log.order_no }}</td>
              <td><span class="tag brand">{{ log.action_label }}</span></td>
              <td>{{ log.operator_name }}</td>
              <td class="small muted">{{ statusText(log.from_status) }} → {{ statusText(log.to_status) }}</td>
              <td class="small" style="max-width: 320px">{{ log.remark || '—' }}</td>
            </tr>
          </tbody>
        </table>
        <div v-if="total > size" class="pager">
          <el-pagination layout="prev, pager, next" :current-page="page" :page-size="size" :total="total" background @current-change="onPage" />
        </div>
      </template>

      <template v-else>
        <EmptyState v-if="!audits.length" icon="shield" title="暂无审计记录" />
        <table v-else class="data mt-8">
          <thead>
            <tr>
              <th>时间</th>
              <th>申请编号</th>
              <th>客服</th>
              <th>客户</th>
              <th>操作类型</th>
              <th>结果</th>
              <th style="text-align: right">详情</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="log in audits" :key="log.id">
              <td class="small muted">{{ formatDate(log.created_at) }}</td>
              <td class="mono">{{ log.request_no }}</td>
              <td>{{ log.operator_name }}</td>
              <td>{{ log.customer_name }}</td>
              <td>{{ log.operation_label }}</td>
              <td>
                <span class="pill" :class="log.operation_result === 'success' ? 'green' : log.operation_result === 'denied' ? 'amber' : 'red'">
                  {{ log.operation_result === 'success' ? '成功' : log.operation_result === 'denied' ? '被拒绝' : '失败' }}
                </span>
              </td>
              <td style="text-align: right">
                <button class="btn btn-ghost btn-sm" @click="openAudit(log)">查看</button>
              </td>
            </tr>
          </tbody>
        </table>
        <div v-if="auditTotal > size" class="pager">
          <el-pagination layout="prev, pager, next" :current-page="auditPage" :page-size="size" :total="auditTotal" background @current-change="onAuditPage" />
        </div>
      </template>
    </div>

    <el-dialog v-model="dialog" title="审计详情" width="560px">
      <template v-if="current">
        <div class="kv"><label>申请编号</label><span class="mono">{{ current.request_no }}</span></div>
        <div class="kv"><label>操作类型</label><span>{{ current.operation_label }}</span></div>
        <div class="kv"><label>执行结果</label><span>{{ current.detail || current.operation_result }}</span></div>
        <div class="json"><label>操作前数据</label><pre>{{ JSON.stringify(current.before_data || {}, null, 2) }}</pre></div>
        <div class="json"><label>操作后数据</label><pre>{{ JSON.stringify(current.after_data || {}, null, 2) }}</pre></div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import http from '../utils/request'
import { formatDate } from '../utils/format'
import { STATUS_META } from '../utils/enums'
import EmptyState from '../components/EmptyState.vue'
import AppIcon from '../components/AppIcon.vue'

const tab = ref('order')
const action = ref('')
const actions = [
  { label: '提交报修', value: 'submit' },
  { label: '审核通过', value: 'review_approve' },
  { label: '审核驳回', value: 'review_reject' },
  { label: '派单', value: 'dispatch' },
  { label: '接单', value: 'accept' },
  { label: '更新进度', value: 'progress' },
  { label: '提交结果', value: 'complete' },
  { label: '验收评价', value: 'evaluate' },
  { label: '申请重开', value: 'reopen' },
]
const logs = ref([])
const total = ref(0)
const page = ref(1)
const size = 12
const audits = ref([])
const auditTotal = ref(0)
const auditPage = ref(1)
const loading = ref(true)
const dialog = ref(false)
const current = ref(null)

function statusText(status) {
  if (!status) return '—'
  return STATUS_META[status]?.label || status
}

async function loadOrders() {
  loading.value = true
  try {
    const data = await http.get('/operation-logs', {
      params: { action: action.value || undefined, page: page.value, size },
    })
    logs.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

async function loadAudits() {
  loading.value = true
  try {
    const data = await http.get('/operation-audit-logs', { params: { page: auditPage.value, size } })
    audits.value = data.items
    auditTotal.value = data.total
  } finally {
    loading.value = false
  }
}

function switchTab(value) {
  tab.value = value
  if (value === 'order') loadOrders()
  else loadAudits()
}

function onPage(value) {
  page.value = value
  loadOrders()
}

function onAuditPage(value) {
  auditPage.value = value
  loadAudits()
}

function openAudit(log) {
  current.value = log
  dialog.value = true
}

async function load() {
  await (tab.value === 'order' ? loadOrders() : loadAudits())
}

onMounted(load)
</script>

<style scoped>
.tabs { display: flex; align-items: center; gap: 6px; padding-bottom: 12px; border-bottom: 1px solid var(--line-soft); }
.tabs button { border: 0; background: transparent; font-size: 13px; color: var(--muted); padding: 7px 13px; border-radius: 9px; cursor: pointer; }
.tabs button.active { background: var(--brand-50); color: var(--brand-700); font-weight: 600; }
.kv { display: flex; gap: 14px; font-size: 12.5px; padding: 7px 0; border-bottom: 1px dashed var(--line-soft); }
.kv label { color: var(--muted); width: 76px; }
.json { margin-top: 14px; }
.json label { font-size: 12px; color: var(--muted); }
.json pre { background: #f8f6ef; border-radius: 10px; padding: 12px; font-size: 11.5px; line-height: 1.6; max-height: 220px; overflow: auto; margin: 8px 0 0; }
</style>
