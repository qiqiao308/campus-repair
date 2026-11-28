<template>
  <div v-if="order">
    <button class="back" @click="$router.back()"><AppIcon name="chevron" :size="13" style="transform: rotate(180deg)" /> 返回</button>

    <div class="head-card card mt-8">
      <div class="head-main">
        <div class="order-no mono">{{ order.order_no }}</div>
        <h2>{{ order.building }} {{ order.room }} · {{ order.fault_category }}</h2>
        <div class="meta">
          <StatusTag :status="order.status" />
          <span :class="['tag', order.urgency === 'urgent' ? 'urgent' : '']">{{ order.urgency_label }}</span>
          <span class="tag">{{ order.source === 'agent' ? '智能客服提交' : order.source === 'support' ? '客服代提交' : '自主提交' }}</span>
          <span class="small muted">提交于 {{ formatDate(order.submit_time) }}</span>
        </div>
      </div>
      <div class="head-actions">
        <button v-if="order.can.accept" class="btn btn-primary" :disabled="acting" @click="doAction('accept')">立即接单</button>
        <button v-if="order.can.progress" class="btn btn-ghost" @click="openDialog('progress')">更新进度</button>
        <button v-if="order.can.complete" class="btn btn-primary" @click="openDialog('complete')">提交维修结果</button>
        <button v-if="order.can.evaluate" class="btn btn-primary" @click="openDialog('evaluate')">验收评价</button>
        <button v-if="order.can.edit" class="btn btn-ghost" @click="openDialog('edit')">修改信息</button>
        <button v-if="order.can.cancel" class="btn btn-ghost" @click="openDialog('cancel')">取消工单</button>
        <button v-if="order.can.reopen" class="btn btn-ghost" @click="openDialog('reopen')">申请重开</button>
        <button v-if="order.can.complaint" class="btn btn-danger" @click="openDialog('complaint')">投诉</button>
      </div>
    </div>

    <div class="detail-grid mt-16">
      <div class="left">
        <div class="card">
          <div class="card-head"><div class="card-title">故障信息</div></div>
          <div class="info-grid">
            <div class="info"><label>报修位置</label><b>{{ order.building }} {{ order.floor }}层 {{ order.room }}</b></div>
            <div class="info"><label>故障分类</label><b>{{ order.fault_category }}</b></div>
            <div class="info"><label>报修人</label><b>{{ order.user?.real_name || order.reporter_name }}</b></div>
            <div class="info"><label>联系电话</label><b class="mono">{{ order.user?.phone || '—' }}</b></div>
            <div class="info"><label>维修人员</label><b>{{ order.staff?.real_name || '待指派' }}</b></div>
            <div class="info"><label>期望上门</label><b>{{ formatDate(order.appointment_time) }}</b></div>
            <div class="info full"><label>故障描述</label><p class="desc">{{ order.fault_description }}</p></div>
          </div>
          <div v-if="order.images?.length" class="images">
            <div v-for="id in order.images" :key="id" class="image"><AuthImage :id="id" /></div>
          </div>
          <div v-if="order.reject_reason" class="notice red mt-12">驳回原因：{{ order.reject_reason }}</div>
          <div v-if="order.cancel_reason" class="notice mt-12">取消原因：{{ order.cancel_reason }}</div>
        </div>

        <div class="card mt-16">
          <div class="card-head"><div class="card-title">维修记录</div><span class="small muted">{{ order.records.length }} 条</span></div>
          <div v-if="!order.records.length" class="empty">维修人员还没有提交记录</div>
          <div v-else class="records">
            <div v-for="record in order.records" :key="record.id" class="record">
              <div class="rec-head">
                <span class="pill" :class="record.record_type === 'result' ? 'green' : record.record_type === 'reopen' ? 'red' : 'blue'">
                  {{ recordLabel(record.record_type) }}
                </span>
                <span class="small muted">{{ record.staff_name || '系统' }} · {{ formatDate(record.created_at) }}</span>
              </div>
              <p class="rec-content">{{ record.content }}</p>
              <div v-if="record.images?.length" class="images">
                <div v-for="id in record.images" :key="id" class="image"><AuthImage :id="id" /></div>
              </div>
            </div>
          </div>
        </div>

        <div class="card mt-16">
          <div class="card-head"><div class="card-title">流转记录</div></div>
          <OrderTimeline :logs="order.logs" />
        </div>
      </div>

      <div class="right">
        <div class="card">
          <div class="card-title">处理进度</div>
          <div class="progress-steps mt-16">
            <div v-for="(step, index) in steps" :key="step.value" class="pstep" :class="{ done: index <= currentStep, current: index === currentStep }">
              <div class="node">{{ index < currentStep ? '✓' : index + 1 }}</div>
              <div class="text">
                <b>{{ step.label }}</b>
                <small>{{ step.time ? formatDate(step.time) : step.hint }}</small>
              </div>
            </div>
          </div>
          <div class="progress mt-12"><i :style="{ width: `${order.progress}%` }"></i></div>
        </div>

        <div v-if="order.evaluation" class="card mt-16">
          <div class="card-title">服务评价</div>
          <div class="stars mt-12">
            <span v-for="n in 5" :key="n" :class="{ on: n <= order.evaluation.rating }">★</span>
            <b>{{ order.evaluation.rating }}.0</b>
          </div>
          <div class="row gap-6 wrap mt-8">
            <span v-for="tag in order.evaluation.tags" :key="tag" class="tag brand">{{ tag }}</span>
          </div>
          <p v-if="order.evaluation.content" class="small muted mt-8">{{ order.evaluation.content }}</p>
        </div>

        <div v-if="order.complaint" class="card mt-16">
          <div class="card-title">投诉记录</div>
          <div class="small mt-8">{{ order.complaint.reason }}</div>
          <div class="pill mt-8" :class="order.complaint.status === 'open' ? 'amber' : 'green'">
            {{ order.complaint.status === 'open' ? '待处理' : '已处理' }}
          </div>
          <p v-if="order.complaint.handle_result" class="small muted mt-8">{{ order.complaint.handle_result }}</p>
        </div>

        <div v-if="order.staff" class="card mt-16">
          <div class="card-title">维修人员</div>
          <div class="row gap-10 mt-12">
            <div class="avatar">{{ order.staff.real_name.slice(-2) }}</div>
            <div>
              <b>{{ order.staff.real_name }}</b>
              <div class="small muted">{{ order.staff.skill_type }}</div>
            </div>
            <a class="phone" :href="`tel:${order.staff.phone || ''}`">
              <AppIcon name="phone" :size="15" />
            </a>
          </div>
        </div>
      </div>
    </div>

    <!-- 通用弹窗 -->
    <el-dialog v-model="dialog.visible" :title="dialog.title" width="480px">
      <div v-if="dialog.type === 'evaluate'" class="dialog-body">
        <label class="dl">维修评分</label>
        <el-rate v-model="evaluateForm.rating" :max="5" show-text :texts="['很差', '较差', '一般', '满意', '非常满意']" />
        <label class="dl mt-16">评价标签</label>
        <div class="row gap-6 wrap">
          <button
            v-for="tag in evaluationTags"
            :key="tag"
            type="button"
            class="tag"
            :class="{ brand: evaluateForm.tags.includes(tag) }"
            @click="toggleTag(tag)"
          >
            {{ tag }}
          </button>
        </div>
        <label class="dl mt-16">评价内容（选填）</label>
        <el-input v-model="evaluateForm.content" type="textarea" :rows="3" maxlength="500" show-word-limit />
      </div>

      <div v-else-if="dialog.type === 'progress' || dialog.type === 'complete'" class="dialog-body">
        <label class="dl">{{ dialog.type === 'complete' ? '维修结果说明' : '本次进度说明' }}</label>
        <el-input v-model="actionForm.content" type="textarea" :rows="4" maxlength="1000" show-word-limit
          :placeholder="dialog.type === 'complete' ? '例如：已更换阀芯并测试，无渗漏。' : '例如：已到现场，正在排查线路。'" />
        <label class="dl mt-16">现场照片（选填）</label>
        <ImageUploader v-model="actionForm.images" :limit="6" />
      </div>

      <div v-else-if="dialog.type === 'edit'" class="dialog-body">
        <label class="dl">故障描述</label>
        <el-input v-model="editForm.fault_description" type="textarea" :rows="4" maxlength="1000" show-word-limit />
        <label class="dl mt-16">紧急程度</label>
        <el-select v-model="editForm.urgency" style="width: 100%">
          <el-option label="一般" value="low" />
          <el-option label="较急" value="normal" />
          <el-option label="紧急" value="urgent" />
        </el-select>
      </div>

      <div v-else class="dialog-body">
        <label class="dl">{{ reasonLabel }}</label>
        <el-input v-model="reason" type="textarea" :rows="3" maxlength="300" show-word-limit :placeholder="reasonPlaceholder" />
      </div>

      <template #footer>
        <button class="btn btn-ghost btn-sm" @click="dialog.visible = false">取消</button>
        <button class="btn btn-primary btn-sm" :disabled="acting" @click="submitDialog">确定</button>
      </template>
    </el-dialog>
  </div>

  <div v-else-if="loading" class="empty">加载中…</div>
  <EmptyState v-else icon="alert" title="工单不存在或无权查看" text="请确认工单编号，或返回工单列表" />
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import http from '../../utils/request'
import { formatDate } from '../../utils/format'
import { useAuthStore } from '../../stores/auth'
import StatusTag from '../../components/StatusTag.vue'
import EmptyState from '../../components/EmptyState.vue'
import OrderTimeline from '../../components/OrderTimeline.vue'
import ImageUploader from '../../components/ImageUploader.vue'
import AuthImage from '../../components/AuthImage.vue'
import AppIcon from '../../components/AppIcon.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const order = ref(null)
const loading = ref(true)
const acting = ref(false)

const dialog = reactive({ visible: false, type: '', title: '' })
const reason = ref('')
const actionForm = reactive({ content: '', images: [] })
const evaluateForm = reactive({ rating: 5, tags: [], content: '' })
const editForm = reactive({ fault_description: '', urgency: 'normal' })
const evaluationTags = ['响应及时', '服务专业', '态度友好', '维修彻底', '沟通顺畅']

const steps = computed(() => {
  if (!order.value) return []
  return [
    { value: 'pending_review', label: '待审核', hint: '等待管理员审核', time: order.value.submit_time },
    { value: 'pending_dispatch', label: '待派单', hint: '等待安排维修人员', time: null },
    { value: 'pending_accept', label: '待接单', hint: '等待维修人员接单', time: null },
    { value: 'processing', label: '维修中', hint: '维修人员处理中', time: order.value.accept_time },
    { value: 'pending_confirm', label: '待验收', hint: '等待确认结果', time: order.value.finish_time },
    { value: 'completed', label: '已完成', hint: '', time: order.value.finish_time },
  ]
})

const currentStep = computed(() => {
  if (!order.value) return 0
  const index = steps.value.findIndex((step) => step.value === order.value.status)
  return index >= 0 ? index : 0
})

const reasonLabel = computed(() => {
  if (dialog.type === 'cancel') return '取消原因'
  if (dialog.type === 'reopen') return '申请重开原因'
  if (dialog.type === 'complaint') return '投诉内容'
  return '说明'
})
const reasonPlaceholder = computed(() => {
  if (dialog.type === 'cancel') return '请说明取消原因，例如问题已自行处理'
  if (dialog.type === 'reopen') return '请说明维修后仍存在的问题'
  if (dialog.type === 'complaint') return '请描述维修服务中遇到的问题'
  return ''
})

function recordLabel(type) {
  return { progress: '维修进度', result: '维修结果', reopen: '重新处理' }[type] || type
}

async function load() {
  loading.value = true
  try {
    order.value = await http.get(`/repair-orders/${route.params.id}`)
  } catch {
    order.value = null
  } finally {
    loading.value = false
  }
}

function openDialog(type) {
  dialog.type = type
  dialog.visible = true
  reason.value = ''
  actionForm.content = ''
  actionForm.images = []
  if (type === 'evaluate') {
    evaluateForm.rating = 5
    evaluateForm.tags = []
    evaluateForm.content = ''
  }
  if (type === 'edit') {
    editForm.fault_description = order.value.fault_description
    editForm.urgency = order.value.urgency
  }
  dialog.title = {
    evaluate: '验收并评价',
    progress: '更新维修进度',
    complete: '提交维修结果',
    edit: '修改报修信息',
    cancel: '取消工单',
    reopen: '申请重新处理',
    complaint: '提交投诉',
  }[type]
}

function toggleTag(tag) {
  const index = evaluateForm.tags.indexOf(tag)
  if (index >= 0) evaluateForm.tags.splice(index, 1)
  else if (evaluateForm.tags.length < 5) evaluateForm.tags.push(tag)
}

async function submitDialog() {
  acting.value = true
  try {
    const id = order.value.id
    if (dialog.type === 'evaluate') {
      if (!evaluateForm.rating) return ElMessage.warning('请选择评分')
      order.value = await http.post(`/repair-orders/${id}/evaluate`, {
        rating: evaluateForm.rating,
        tags: evaluateForm.tags,
        content: evaluateForm.content || null,
      })
      ElMessage.success('评价已提交，感谢你的反馈')
    } else if (dialog.type === 'progress') {
      if (actionForm.content.trim().length < 2) return ElMessage.warning('请填写进度说明')
      order.value = await http.post(`/repair-orders/${id}/progress`, {
        content: actionForm.content.trim(),
        images: actionForm.images,
      })
      ElMessage.success('进度已更新')
    } else if (dialog.type === 'complete') {
      if (actionForm.content.trim().length < 2) return ElMessage.warning('请填写维修结果')
      order.value = await http.post(`/repair-orders/${id}/complete`, {
        content: actionForm.content.trim(),
        images: actionForm.images,
      })
      ElMessage.success('维修结果已提交')
    } else if (dialog.type === 'edit') {
      order.value = await http.put(`/repair-orders/${id}`, {
        fault_description: editForm.fault_description,
        urgency: editForm.urgency,
      })
      ElMessage.success('工单已更新')
    } else if (dialog.type === 'cancel') {
      if (!reason.value.trim()) return ElMessage.warning('请填写取消原因')
      order.value = await http.post(`/repair-orders/${id}/cancel`, { reason: reason.value.trim() })
      ElMessage.success('工单已取消')
    } else if (dialog.type === 'reopen') {
      if (!reason.value.trim()) return ElMessage.warning('请填写重开原因')
      order.value = await http.post(`/repair-orders/${id}/reopen`, { reason: reason.value.trim() })
      ElMessage.success('已申请重新处理')
    } else if (dialog.type === 'complaint') {
      if (reason.value.trim().length < 5) return ElMessage.warning('请把投诉内容写清楚（至少 5 个字）')
      await http.post(`/repair-orders/${id}/complaint`, { reason: reason.value.trim() })
      ElMessage.success('投诉已提交')
      await load()
    }
    dialog.visible = false
  } catch {
    /* 错误提示由拦截器处理 */
  } finally {
    acting.value = false
  }
}

async function doAction(type) {
  acting.value = true
  try {
    order.value = await http.post(`/repair-orders/${order.value.id}/${type}`)
    ElMessage.success(type === 'accept' ? '已接单，请尽快上门处理' : '操作成功')
  } finally {
    acting.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.back { border: 0; background: transparent; color: var(--muted); font-size: 12.5px; display: inline-flex; align-items: center; gap: 2px; cursor: pointer; }
.head-card { display: flex; gap: 16px; align-items: flex-start; flex-wrap: wrap; }
.head-main { flex: 1; min-width: 260px; }
.order-no { font-size: 11.5px; color: var(--muted); letter-spacing: 0.4px; }
.head-main h2 { font-size: 21px; margin-top: 6px; }
.meta { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-top: 12px; }
.head-actions { display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
.detail-grid { display: grid; grid-template-columns: minmax(0, 1fr) 320px; gap: 16px; align-items: start; }
.info-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px 18px; }
.info label { display: block; font-size: 11.5px; color: var(--muted); margin-bottom: 4px; }
.info b { font-size: 13.5px; }
.info.full { grid-column: 1 / -1; }
.desc { font-size: 13.5px; line-height: 1.75; color: var(--ink-2); white-space: pre-wrap; }
.images { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 14px; }
.image { width: 108px; height: 108px; }
.image :deep(.auth-image) { height: 108px; border-radius: 12px; }
.records { display: flex; flex-direction: column; gap: 14px; }
.record { padding: 14px; border-radius: 12px; background: #fbfaf5; border: 1px solid var(--line-soft); }
.rec-head { display: flex; align-items: center; gap: 10px; }
.rec-content { font-size: 13px; line-height: 1.7; margin-top: 8px; white-space: pre-wrap; }
.progress-steps { display: flex; flex-direction: column; gap: 2px; }
.pstep { display: flex; gap: 10px; position: relative; padding-bottom: 16px; }
.pstep::before { content: ""; position: absolute; left: 13px; top: 28px; bottom: 0; width: 1px; background: var(--line); }
.pstep:last-child::before { display: none; }
.pstep .node { width: 27px; height: 27px; border-radius: 50%; background: #f1efe6; color: var(--muted); font-size: 11.5px; display: grid; place-items: center; flex: 0 0 auto; z-index: 1; }
.pstep.done .node { background: var(--brand-50); color: var(--brand-700); }
.pstep.current .node { background: var(--brand-800); color: #fff; }
.pstep b { font-size: 13px; display: block; }
.pstep small { font-size: 11px; color: var(--muted); }
.stars { display: flex; align-items: center; gap: 3px; color: #dcd8cc; font-size: 18px; }
.stars .on { color: #e3a24b; }
.stars b { margin-left: 6px; font-size: 15px; color: var(--ink); }
.phone { margin-left: auto; width: 34px; height: 34px; border-radius: 50%; background: var(--brand-50); color: var(--brand-700); display: grid; place-items: center; }
.dl { display: block; font-size: 13px; font-weight: 600; margin-bottom: 8px; }
.dialog-body { padding: 2px 2px 6px; }
@media (max-width: 1080px) {
  .detail-grid { grid-template-columns: 1fr; }
  .info-grid { grid-template-columns: 1fr; }
}
</style>
