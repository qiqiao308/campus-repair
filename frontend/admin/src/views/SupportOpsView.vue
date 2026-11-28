<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">客服与授权</h2>
        <p class="section-sub">查看客服发起的代客操作、客户授权状态与执行审计。</p>
      </div>
      <button class="btn btn-ghost" @click="load"><AppIcon name="refresh" :size="15" /> 刷新</button>
    </div>

    <div class="grid grid-4 mt-20">
      <StatCard label="代客申请" :value="total" icon="shield" tone="green" hint="客服发起" />
      <StatCard label="待客户授权" :value="pendingCount" icon="clock" tone="amber" hint="尚未生效" />
      <StatCard label="已执行" :value="executedCount" icon="check" tone="blue" hint="授权后完成" />
      <StatCard label="审计记录" :value="auditTotal" icon="history" tone="green" hint="全部留痕" />
    </div>

    <div class="card mt-16">
      <div class="tabs">
        <button :class="{ active: tab === 'requests' }" @click="tab = 'requests'">代客操作申请</button>
        <button :class="{ active: tab === 'audit' }" @click="tab = 'audit'">操作审计</button>
        <div class="grow"></div>
        <el-select v-if="tab === 'requests'" v-model="status" placeholder="全部状态" clearable size="small" style="width: 150px" @change="loadRequests">
          <el-option label="待客户授权" value="pending" />
          <el-option label="已授权待执行" value="authorized" />
          <el-option label="已执行" value="executed" />
          <el-option label="客户已拒绝" value="rejected" />
          <el-option label="执行失败" value="failed" />
        </el-select>
      </div>

      <div v-if="loading" class="empty">加载中…</div>

      <template v-else-if="tab === 'requests'">
        <EmptyState v-if="!requests.length" icon="shield" title="暂无代客操作申请" text="客服在客户端工作台可发起申请" />
        <table v-else class="data mt-8">
          <thead>
            <tr>
              <th>申请编号</th>
              <th>客户</th>
              <th>客服</th>
              <th>操作类型</th>
              <th>操作对象</th>
              <th>状态</th>
              <th>申请时间</th>
              <th style="text-align: right">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in requests" :key="item.id">
              <td class="mono">{{ item.request_no }}</td>
              <td>{{ item.customer_name }}</td>
              <td>{{ item.operator_name }}</td>
              <td>{{ item.operation_label }}</td>
              <td>{{ item.target_title }}</td>
              <td><span class="pill" :class="statusMeta(item).tone">{{ statusMeta(item).label }}</span></td>
              <td class="small muted">{{ formatDate(item.created_at) }}</td>
              <td style="text-align: right">
                <button class="btn btn-ghost btn-sm" @click="showRequest(item)">详情</button>
              </td>
            </tr>
          </tbody>
        </table>
      </template>

      <template v-else>
        <EmptyState v-if="!audits.length" icon="history" title="暂无审计记录" />
        <table v-else class="data mt-8">
          <thead>
            <tr>
              <th>审计编号</th>
              <th>申请编号</th>
              <th>客服</th>
              <th>客户</th>
              <th>操作类型</th>
              <th>结果</th>
              <th>时间</th>
              <th style="text-align: right">详情</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="log in audits" :key="log.id">
              <td class="mono">#{{ log.id }}</td>
              <td class="mono">{{ log.request_no }}</td>
              <td>{{ log.operator_name }}</td>
              <td>{{ log.customer_name }}</td>
              <td>{{ log.operation_label }}</td>
              <td>
                <span class="pill" :class="log.operation_result === 'success' ? 'green' : log.operation_result === 'denied' ? 'amber' : 'red'">
                  {{ log.operation_result === 'success' ? '成功' : log.operation_result === 'denied' ? '被拒绝' : '失败' }}
                </span>
              </td>
              <td class="small muted">{{ formatDate(log.created_at) }}</td>
              <td style="text-align: right">
                <button class="btn btn-ghost btn-sm" @click="showAudit(log)">查看</button>
              </td>
            </tr>
          </tbody>
        </table>
        <div v-if="auditTotal > auditSize" class="pager">
          <el-pagination layout="prev, pager, next" :current-page="auditPage" :page-size="auditSize" :total="auditTotal" background @current-change="onAuditPage" />
        </div>
      </template>
    </div>

    <el-drawer v-model="drawer" title="代客操作详情" size="480px">
      <template v-if="current">
        <div class="row gap-8">
          <span class="pill" :class="statusMeta(current).tone">{{ statusMeta(current).label }}</span>
          <span class="mono small muted">{{ current.request_no }}</span>
        </div>
        <div class="kv"><label>客户</label><span>{{ current.customer_name }}</span></div>
        <div class="kv"><label>客服</label><span>{{ current.operator_name }}</span></div>
        <div class="kv"><label>操作类型</label><span>{{ current.operation_label }}</span></div>
        <div class="kv"><label>操作对象</label><span>{{ current.target_title }}</span></div>
        <div class="kv"><label>申请原因</label><span>{{ current.reason }}</span></div>
        <div class="kv"><label>授权时间</label><span>{{ formatDate(current.authorized_at) }}</span></div>
        <div class="kv"><label>有效期至</label><span>{{ formatDate(current.expires_at) }}</span></div>
        <div class="kv"><label>执行时间</label><span>{{ formatDate(current.executed_at) }}</span></div>
        <div v-if="current.execution_result" class="kv"><label>执行结果</label><span>{{ current.execution_result }}</span></div>
        <div class="params-block">
          <label>操作参数</label>
          <pre>{{ JSON.stringify(current.operation_params, null, 2) }}</pre>
        </div>
      </template>
    </el-drawer>

    <el-dialog v-model="auditDialog" title="审计记录详情" width="560px">
      <template v-if="currentAudit">
        <div class="kv"><label>申请编号</label><span class="mono">{{ currentAudit.request_no }}</span></div>
        <div class="kv"><label>执行结果</label><span>{{ currentAudit.detail || currentAudit.operation_result }}</span></div>
        <div class="json-block">
          <label>操作前</label>
          <pre>{{ JSON.stringify(currentAudit.before_data || {}, null, 2) }}</pre>
        </div>
        <div class="json-block">
          <label>操作后</label>
          <pre>{{ JSON.stringify(currentAudit.after_data || {}, null, 2) }}</pre>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import http from '../utils/request'
import { formatDate } from '../utils/format'
import { OPERATION_STATUS_META } from '../utils/enums'
import StatCard from '../components/StatCard.vue'
import EmptyState from '../components/EmptyState.vue'
import AppIcon from '../components/AppIcon.vue'

const tab = ref('requests')
const status = ref('')
const requests = ref([])
const total = ref(0)
const audits = ref([])
const auditTotal = ref(0)
const auditPage = ref(1)
const auditSize = 10
const loading = ref(true)
const drawer = ref(false)
const auditDialog = ref(false)
const current = ref(null)
const currentAudit = ref(null)
const all = ref([])

const pendingCount = computed(() => all.value.filter((item) => item.status === 'pending').length)
const executedCount = computed(() => all.value.filter((item) => item.status === 'executed').length)

function statusMeta(item) {
  if (item.status === 'authorized' && item.expired) return OPERATION_STATUS_META.expired
  return OPERATION_STATUS_META[item.status] || { label: item.status, tone: 'gray' }
}

async function loadRequests() {
  loading.value = true
  try {
    const [pageData, allData] = await Promise.all([
      http.get('/operation-requests', { params: { status: status.value || undefined, page: 1, size: 50 } }),
      http.get('/operation-requests', { params: { size: 100 } }),
    ])
    requests.value = pageData.items
    total.value = pageData.total
    all.value = allData.items
  } finally {
    loading.value = false
  }
}

async function loadAudits() {
  loading.value = true
  try {
    const data = await http.get('/operation-audit-logs', { params: { page: auditPage.value, size: auditSize } })
    audits.value = data.items
    auditTotal.value = data.total
  } finally {
    loading.value = false
  }
}

async function load() {
  await Promise.all([loadRequests(), loadAudits()])
}

function onAuditPage(value) {
  auditPage.value = value
  loadAudits()
}

function showRequest(item) {
  current.value = item
  drawer.value = true
}

function showAudit(log) {
  currentAudit.value = log
  auditDialog.value = true
}

onMounted(load)
</script>

<style scoped>
.tabs { display: flex; align-items: center; gap: 6px; padding-bottom: 12px; border-bottom: 1px solid var(--line-soft); }
.tabs button { border: 0; background: transparent; font-size: 13px; color: var(--muted); padding: 7px 13px; border-radius: 9px; cursor: pointer; }
.tabs button.active { background: var(--brand-50); color: var(--brand-700); font-weight: 600; }
.kv { display: flex; gap: 14px; font-size: 12.5px; padding: 7px 0; border-bottom: 1px dashed var(--line-soft); }
.kv label { color: var(--muted); width: 76px; flex: 0 0 auto; }
.params-block { margin-top: 16px; }
.params-block label { font-size: 12px; color: var(--muted); }
.params-block pre, .json-block pre { background: #f8f6ef; border-radius: 10px; padding: 12px; font-size: 11.5px; overflow-x: auto; margin: 8px 0 0; line-height: 1.6; max-height: 240px; }
.json-block { margin-top: 14px; }
.json-block label { font-size: 12px; color: var(--muted); }
</style>
