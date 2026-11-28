<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">审核派单</h2>
        <p class="section-sub">智能客服可给出分类与人员匹配建议，最终审核与派单仍由管理员确认。</p>
      </div>
      <div class="row gap-8">
        <span class="pill amber">待审核 {{ pendingReview.length }}</span>
        <span class="pill blue">待派单 {{ pendingDispatch.length }}</span>
        <span class="pill green">待接单 {{ pendingAccept.length }}</span>
      </div>
    </div>

    <div class="card mt-20">
      <div class="tabs">
        <button v-for="tab in tabs" :key="tab.value" :class="{ active: tab.value === activeTab }" @click="switchTab(tab.value)">
          {{ tab.label }}
          <span class="count">{{ countOf(tab.value) }}</span>
        </button>
        <div class="grow"></div>
        <button class="btn btn-ghost btn-sm" @click="loadAll"><AppIcon name="refresh" :size="14" /> 刷新</button>
      </div>

      <div v-if="loading" class="empty">加载中…</div>
      <EmptyState v-else-if="!currentList.length" icon="check" title="当前没有待处理工单" text="新的报修会实时出现在这里" />
      <table v-else class="data mt-8">
        <thead>
          <tr>
            <th>工单编号</th>
            <th>报修位置</th>
            <th>故障类型</th>
            <th>报修人</th>
            <th>提交时间</th>
            <th>紧急程度</th>
            <th style="text-align: right">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="order in currentList" :key="order.id">
            <td class="mono">{{ order.order_no }}</td>
            <td>
              <div class="cell-strong">{{ order.building }} {{ order.room }}</div>
              <div class="cell-sub">{{ order.floor }} 层</div>
            </td>
            <td>{{ order.fault_category }}</td>
            <td>{{ order.reporter_name }}</td>
            <td class="small muted">{{ formatDate(order.submit_time) }}</td>
            <td><span class="tag" :class="{ urgent: order.urgency === 'urgent' }">{{ order.urgency_label }}</span></td>
            <td style="text-align: right">
              <button v-if="activeTab === 'review'" class="btn btn-primary btn-sm" @click="openReview(order)">审核</button>
              <button v-else-if="activeTab === 'dispatch'" class="btn btn-primary btn-sm" @click="openDispatch(order)">派单</button>
              <button v-else class="btn btn-ghost btn-sm" @click="openDispatch(order)">调整</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 审核 -->
    <el-dialog v-model="reviewDialog" title="审核报修工单" width="520px">
      <div v-if="current" class="dlg-body">
        <div class="order-brief">
          <div class="between">
            <b>{{ current.building }} {{ current.room }} · {{ current.fault_category }}</b>
            <span class="tag" :class="{ urgent: current.urgency === 'urgent' }">{{ current.urgency_label }}</span>
          </div>
          <p>{{ current.fault_description }}</p>
          <div class="small muted">报修人：{{ current.reporter_name }} · {{ formatDate(current.submit_time) }}</div>
        </div>
        <div v-if="detail?.suggestion" class="notice mt-12">
          <AppIcon name="sparkles" :size="15" style="margin-top: 2px" />
          <div>智能分类建议：{{ detail.fault_category }}。审核时可参考，但派单由你确认。</div>
        </div>
        <label class="dl mt-16">审核意见</label>
        <el-input v-model="reviewRemark" type="textarea" :rows="3" maxlength="200" placeholder="通过可不填；驳回请说明原因" />
        <div class="row gap-8 mt-16">
          <button class="btn btn-primary" :disabled="acting" @click="submitReview(true)">审核通过</button>
          <button class="btn btn-danger" :disabled="acting" @click="submitReview(false)">驳回</button>
        </div>
      </div>
    </el-dialog>

    <!-- 派单 -->
    <el-dialog v-model="dispatchDialog" title="分派维修人员" width="540px">
      <div v-if="current" class="dlg-body">
        <div class="order-brief">
          <div class="between">
            <b>{{ current.building }} {{ current.room }} · {{ current.fault_category }}</b>
            <StatusTag :status="current.status" />
          </div>
          <p>{{ current.fault_description }}</p>
          <div v-if="current.staff_name" class="small muted">当前维修人员：{{ current.staff_name }}（可调整）</div>
        </div>

        <div class="row gap-6 mt-12 wrap">
          <span class="small muted">推荐：</span>
          <button v-for="staff in recommend" :key="staff.id" class="tag brand" style="cursor: pointer" @click="dispatchForm.staff_id = staff.id">
            {{ staff.real_name }} · {{ staff.skill_type }} · 在办 {{ staff.active_orders }}
          </button>
        </div>

        <label class="dl mt-16">选择维修人员</label>
        <el-select v-model="dispatchForm.staff_id" placeholder="请选择" style="width: 100%">
          <el-option v-for="staff in staffList" :key="staff.id" :value="staff.id" :label="`${staff.real_name}（${staff.skill_type}）· 在办 ${staff.active_orders}`" />
        </el-select>
        <label class="dl mt-16">派单备注（选填）</label>
        <el-input v-model="dispatchForm.remark" maxlength="200" placeholder="例如：请优先处理，学生反映影响上课" />
        <button class="btn btn-primary btn-block mt-16" :disabled="acting || !dispatchForm.staff_id" @click="submitDispatch">
          确认派单
        </button>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import http from '../utils/request'
import { formatDate } from '../utils/format'
import StatusTag from '../components/StatusTag.vue'
import EmptyState from '../components/EmptyState.vue'
import AppIcon from '../components/AppIcon.vue'

const route = useRoute()
const tabs = [
  { label: '待审核', value: 'review' },
  { label: '待派单', value: 'dispatch' },
  { label: '待接单', value: 'accept' },
]
const activeTab = ref('review')
const pendingReview = ref([])
const pendingDispatch = ref([])
const pendingAccept = ref([])
const loading = ref(true)
const staffList = ref([])
const recommend = ref([])
const reviewDialog = ref(false)
const dispatchDialog = ref(false)
const current = ref(null)
const detail = ref(null)
const reviewRemark = ref('')
const acting = ref(false)
const dispatchForm = reactive({ staff_id: null, remark: '' })

const currentList = computed(() => {
  if (activeTab.value === 'review') return pendingReview.value
  if (activeTab.value === 'dispatch') return pendingDispatch.value
  return pendingAccept.value
})

function countOf(value) {
  return { review: pendingReview.value.length, dispatch: pendingDispatch.value.length, accept: pendingAccept.value.length }[value]
}

async function loadAll() {
  loading.value = true
  try {
    const [reviewData, dispatchData, acceptData, staffData] = await Promise.all([
      http.get('/repair-orders', { params: { status: 'pending_review', size: 50 } }),
      http.get('/repair-orders', { params: { status: 'pending_dispatch', size: 50 } }),
      http.get('/repair-orders', { params: { status: 'pending_accept', size: 50 } }),
      http.get('/repair-staff'),
    ])
    pendingReview.value = reviewData.items
    pendingDispatch.value = dispatchData.items
    pendingAccept.value = acceptData.items
    staffList.value = staffData
    if (route.query.focus) {
      const id = Number(route.query.focus)
      const target = [...reviewData.items, ...dispatchData.items, ...acceptData.items].find((item) => item.id === id)
      if (target) {
        if (target.status === 'pending_review') await openReview(target)
        else await openDispatch(target)
      }
    }
  } finally {
    loading.value = false
  }
}

function switchTab(value) {
  activeTab.value = value
}

async function openReview(order) {
  current.value = order
  detail.value = await http.get(`/repair-orders/${order.id}`)
  reviewRemark.value = ''
  reviewDialog.value = true
}

async function submitReview(approved) {
  acting.value = true
  try {
    await http.post(`/repair-orders/${current.value.id}/review`, {
      approved,
      remark: reviewRemark.value || null,
    })
    ElMessage.success(approved ? '审核通过，请及时派单' : '已驳回该工单')
    reviewDialog.value = false
    await loadAll()
    if (approved) {
      activeTab.value = 'dispatch'
      const target = pendingDispatch.value.find((item) => item.id === current.value.id)
      if (target) await openDispatch(target)
    }
  } finally {
    acting.value = false
  }
}

async function openDispatch(order) {
  current.value = order
  dispatchForm.staff_id = null
  dispatchForm.remark = ''
  dispatchDialog.value = true
  recommend.value = await http.get('/repair-staff/recommend', { params: { category: order.fault_category } })
}

async function submitDispatch() {
  acting.value = true
  try {
    await http.post(`/repair-orders/${current.value.id}/dispatch`, {
      staff_id: dispatchForm.staff_id,
      remark: dispatchForm.remark || null,
    })
    ElMessage.success('派单成功，已通知维修人员')
    dispatchDialog.value = false
    await loadAll()
  } finally {
    acting.value = false
  }
}

onMounted(loadAll)
</script>

<style scoped>
.tabs { display: flex; align-items: center; gap: 6px; padding-bottom: 12px; border-bottom: 1px solid var(--line-soft); }
.tabs > button { border: 0; background: transparent; color: var(--muted); font-size: 13px; padding: 7px 13px; border-radius: 9px; cursor: pointer; display: flex; align-items: center; gap: 6px; }
.tabs > button.active { background: var(--brand-50); color: var(--brand-700); font-weight: 600; }
.count { font-size: 11px; background: var(--brand-100); color: var(--brand-700); border-radius: 999px; padding: 1px 6px; }
.order-brief { background: #fbfaf5; border: 1px solid var(--line-soft); border-radius: 12px; padding: 14px; }
.order-brief p { font-size: 12.5px; line-height: 1.7; margin: 8px 0; color: var(--ink-2); }
.dl { display: block; font-size: 13px; font-weight: 600; margin-bottom: 7px; }
</style>
