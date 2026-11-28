<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">维修工作台</h2>
        <p class="section-sub">待接单任务请及时响应，处理过程记得留痕，方便学生跟踪进度。</p>
      </div>
      <el-dropdown trigger="click" @command="changeStatus">
        <span class="pill" :class="staff?.work_status === 'on_duty' ? 'green' : 'gray'" style="cursor: pointer">
          {{ staff?.work_status_label || '在岗' }} · 切换状态
        </span>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item command="on_duty">在岗</el-dropdown-item>
            <el-dropdown-item command="busy">忙碌</el-dropdown-item>
            <el-dropdown-item command="off_duty">离岗</el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>

    <div class="grid grid-4 mt-20">
      <StatCard label="待接单" :value="counts.pending_accept" icon="bell" tone="amber" hint="请尽快接单" />
      <StatCard label="维修中" :value="counts.processing" icon="wrench" tone="green" hint="正在处理" />
      <StatCard label="待验收" :value="counts.pending_confirm" icon="clock" tone="blue" hint="等待学生确认" />
      <StatCard label="服务评分" :value="staff?.rating ?? '—'" icon="star" tone="amber" :hint="`累计完成 ${staff?.completed_count || 0} 单`" />
    </div>

    <div class="work-grid mt-16">
      <div class="left">
        <div class="card">
          <div class="card-head">
            <div class="card-title">我的维修任务</div>
            <div class="tabs">
              <button v-for="tab in tabs" :key="tab.value" :class="{ active: status === tab.value }" @click="changeTab(tab.value)">
                {{ tab.label }}
              </button>
            </div>
          </div>

          <div v-if="loading" class="empty">加载中…</div>
          <EmptyState v-else-if="!orders.length" icon="wrench" title="暂无任务" text="新的派单会通过消息通知提醒你" />
          <div v-else class="task-list">
            <div
              v-for="order in orders"
              :key="order.id"
              class="task"
              :class="{ active: selected?.id === order.id }"
              @click="select(order)"
            >
              <div class="avatar light">{{ (order.reporter_name || '学').slice(-2) }}</div>
              <div class="body">
                <div class="line1">
                  <b>{{ order.building }} {{ order.room }}</b>
                  <span class="tag">{{ order.fault_category }}</span>
                  <span v-if="order.urgency === 'urgent'" class="tag urgent">紧急</span>
                </div>
                <div class="desc">{{ order.fault_description }}</div>
                <div class="meta">
                  <span class="mono">{{ order.order_no }}</span>
                  <span>提交 {{ formatDate(order.submit_time) }}</span>
                </div>
              </div>
              <div class="right">
                <StatusTag :status="order.status" />
                <button v-if="order.status === 'pending_accept'" class="btn btn-primary btn-sm mt-8" :disabled="acting" @click.stop="accept(order)">立即接单</button>
                <button v-else-if="order.status === 'processing'" class="btn btn-ghost btn-sm mt-8" @click.stop="select(order)">继续处理</button>
                <span v-else class="small muted mt-8">查看详情</span>
              </div>
            </div>
          </div>
        </div>

        <div class="bottom-grid mt-16">
          <div class="card">
            <div class="card-title">今日日程</div>
            <div class="schedule mt-12">
              <div v-for="item in todaySchedule" :key="item.id" class="sched">
                <span class="time">{{ formatTime(item.appointment_time) }}</span>
                <span class="line"></span>
                <span class="text">{{ item.building }} {{ item.room }} · {{ item.fault_category }}</span>
              </div>
              <div v-if="!todaySchedule.length" class="small muted">今天没有预约上门任务</div>
            </div>
          </div>
          <div class="card">
            <div class="card-title">我的服务表现</div>
            <div class="perf mt-12">
              <div class="score">{{ staff?.rating ?? '—' }}<small>分</small></div>
              <div class="stars">
                <span v-for="n in 5" :key="n" :class="{ on: n <= Math.round(staff?.rating || 0) }">★</span>
              </div>
              <div class="small muted mt-4">累计完成 {{ staff?.completed_count || 0 }} 单 · 在办 {{ counts.processing + counts.pending_accept }} 单</div>
            </div>
          </div>
        </div>
      </div>

      <div class="right card">
        <template v-if="detail">
          <div class="card-head">
            <div class="card-title">当前任务详情</div>
            <span class="small muted mono">{{ detail.order_no }}</span>
          </div>

          <div class="detail-info">
            <div><label>报修人</label><b>{{ detail.user?.real_name }}</b></div>
            <div><label>联系电话</label><b class="mono">{{ detail.user?.phone || '—' }}</b></div>
            <div class="full"><label>位置</label><b>{{ detail.building }} {{ detail.floor }}层 {{ detail.room }}</b></div>
            <div class="full"><label>故障描述</label><p>{{ detail.fault_description }}</p></div>
            <div><label>预约时间</label><b>{{ formatDate(detail.appointment_time) }}</b></div>
            <div><label>故障分类</label><b>{{ detail.fault_category }}</b></div>
          </div>

          <div v-if="detail.images?.length" class="photos">
            <div v-for="id in detail.images" :key="id" class="photo"><AuthImage :id="id" /></div>
          </div>

          <div class="mini-flow">
            <div v-for="(step, index) in flow" :key="step.label" class="fstep" :class="{ done: index <= flowIndex, current: index === flowIndex }">
              <span class="dot"></span>
              <span class="label">{{ step.label }}</span>
            </div>
          </div>

          <div v-if="detail.can.progress || detail.can.complete" class="work-area">
            <label class="dl">填写维修过程</label>
            <el-input v-model="note" type="textarea" :rows="3" maxlength="500" show-word-limit placeholder="记录排查过程、更换配件或需要学生注意的事项" />
            <div class="row gap-8 mt-8">
              <ImageUploader v-model="images" :limit="3" />
            </div>
            <div class="row gap-8 mt-12">
              <button class="btn btn-ghost btn-sm" :disabled="acting" @click="submitProgress">更新维修进度</button>
              <button class="btn btn-primary btn-sm" :disabled="acting" @click="submitComplete">提交维修结果</button>
            </div>
          </div>
          <div v-else-if="detail.status === 'pending_accept'" class="notice amber mt-12">
            请先接单，接单后即可更新维修进度。
          </div>
          <div v-else class="notice mt-12">
            当前状态：{{ detail.status_label }}。{{ detail.status === 'pending_confirm' ? '等待学生验收评价。' : '' }}
          </div>
        </template>
        <EmptyState v-else icon="wrench" title="选择一条任务" text="点击左侧任务查看报修详情与现场照片" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import http from '../../utils/request'
import { formatDate, formatTime } from '../../utils/format'
import StatCard from '../../components/StatCard.vue'
import StatusTag from '../../components/StatusTag.vue'
import EmptyState from '../../components/EmptyState.vue'
import AuthImage from '../../components/AuthImage.vue'
import ImageUploader from '../../components/ImageUploader.vue'

const tabs = [
  { label: '全部', value: '' },
  { label: '待接单', value: 'pending_accept' },
  { label: '维修中', value: 'processing' },
  { label: '待验收', value: 'pending_confirm' },
]
const status = ref('')
const orders = ref([])
const detail = ref(null)
const selected = ref(null)
const staff = ref(null)
const note = ref('')
const images = ref([])
const loading = ref(true)
const acting = ref(false)

const flow = [{ label: '已派单' }, { label: '已接单' }, { label: '维修中' }, { label: '待验收' }]

const counts = computed(() => ({
  pending_accept: orders.value.filter((item) => item.status === 'pending_accept').length,
  processing: orders.value.filter((item) => item.status === 'processing').length,
  pending_confirm: orders.value.filter((item) => item.status === 'pending_confirm').length,
}))

const flowIndex = computed(() => {
  const map = { pending_accept: 0, processing: 2, pending_confirm: 3, completed: 3 }
  return map[detail.value?.status] ?? 0
})

const todaySchedule = computed(() => {
  const today = new Date().toDateString()
  return orders.value
    .filter((item) => item.appointment_time && new Date(item.appointment_time).toDateString() === today)
    .slice(0, 4)
})

async function loadStaff() {
  try {
    staff.value = await http.get('/repair-staff/me', { silent: true })
  } catch {
    staff.value = null
  }
}

async function loadOrders() {
  loading.value = true
  try {
    const data = await http.get('/repair-orders', { params: { status: status.value || undefined, size: 50 } })
    orders.value = data.items
    if (!selected.value && orders.value.length) {
      // 优先展示需要处理的任务，而不是已完成的历史单
      const priority = { pending_accept: 0, processing: 1, pending_confirm: 2, completed: 9 }
      const first = [...orders.value].sort(
        (a, b) => (priority[a.status] ?? 5) - (priority[b.status] ?? 5),
      )[0]
      await select(first)
    } else if (selected.value) {
      const still = orders.value.find((item) => item.id === selected.value.id)
      if (still) await select(still)
      else if (orders.value.length) await select(orders.value[0])
      else {
        selected.value = null
        detail.value = null
      }
    }
  } finally {
    loading.value = false
  }
}

async function select(order) {
  selected.value = order
  note.value = ''
  images.value = []
  detail.value = await http.get(`/repair-orders/${order.id}`)
}

function changeTab(value) {
  status.value = value
  loadOrders()
}

async function accept(order) {
  acting.value = true
  try {
    await http.post(`/repair-orders/${order.id}/accept`)
    ElMessage.success('已接单，请尽快联系报修人')
    await loadOrders()
    await loadStaff()
  } finally {
    acting.value = false
  }
}

async function submitProgress() {
  if (!note.value.trim()) return ElMessage.warning('请填写本次维修进度')
  acting.value = true
  try {
    detail.value = await http.post(`/repair-orders/${detail.value.id}/progress`, {
      content: note.value.trim(),
      images: images.value,
    })
    note.value = ''
    images.value = []
    ElMessage.success('进度已更新，学生将收到通知')
    await loadOrders()
  } finally {
    acting.value = false
  }
}

async function submitComplete() {
  if (!note.value.trim()) return ElMessage.warning('请填写维修结果说明')
  acting.value = true
  try {
    detail.value = await http.post(`/repair-orders/${detail.value.id}/complete`, {
      content: note.value.trim(),
      images: images.value,
    })
    note.value = ''
    images.value = []
    ElMessage.success('维修结果已提交，等待学生验收')
    await loadOrders()
    await loadStaff()
  } finally {
    acting.value = false
  }
}

async function changeStatus(value) {
  staff.value = await http.post(`/repair-staff/me/status?work_status=${value}`)
  ElMessage.success('工作状态已更新')
}

onMounted(async () => {
  await Promise.all([loadStaff(), loadOrders()])
})
</script>

<style scoped>
.work-grid { display: grid; grid-template-columns: minmax(0, 1fr) 340px; gap: 16px; align-items: start; }
.tabs { display: flex; gap: 4px; }
.tabs button { border: 0; background: transparent; font-size: 12.5px; color: var(--muted); padding: 6px 11px; border-radius: 8px; cursor: pointer; }
.tabs button.active { background: var(--brand-50); color: var(--brand-700); font-weight: 600; }
.task-list { display: flex; flex-direction: column; }
.task { display: flex; gap: 12px; padding: 13px 10px; border-radius: 12px; cursor: pointer; border-bottom: 1px solid var(--line-soft); }
.task:hover { background: #fbfaf5; }
.task.active { background: var(--brand-50); border-color: transparent; }
.task .body { flex: 1; min-width: 0; }
.line1 { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; }
.line1 b { font-size: 13.5px; }
.desc { font-size: 12px; color: var(--muted); margin-top: 3px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.meta { display: flex; gap: 12px; font-size: 11px; color: var(--muted-2); margin-top: 5px; }
.task .right { text-align: right; flex: 0 0 auto; display: flex; flex-direction: column; align-items: flex-end; }
.bottom-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.sched { display: flex; align-items: center; gap: 9px; padding: 6px 0; font-size: 12.5px; }
.sched .time { font-weight: 600; color: var(--brand-700); width: 42px; }
.sched .line { width: 6px; height: 6px; border-radius: 50%; background: var(--brand-500); }
.sched .text { color: var(--ink-2); }
.perf { display: flex; flex-direction: column; align-items: flex-start; }
.score { font-size: 40px; font-weight: 700; letter-spacing: -1.5px; color: var(--brand-700); line-height: 1; }
.score small { font-size: 13px; margin-left: 3px; color: var(--muted); font-weight: 500; }
.stars { color: #ddd8ca; font-size: 17px; margin-top: 6px; }
.stars .on { color: #e3a24b; }
.right { position: sticky; top: 0; }
.detail-info { display: grid; grid-template-columns: 1fr 1fr; gap: 11px 14px; }
.detail-info .full { grid-column: 1 / -1; }
.detail-info label { display: block; font-size: 10.5px; color: var(--muted); margin-bottom: 2px; }
.detail-info b { font-size: 12.5px; }
.detail-info p { font-size: 12.5px; line-height: 1.65; color: var(--ink-2); }
.photos { display: flex; gap: 8px; margin-top: 12px; }
.photo { width: 92px; height: 77px; }
.photo :deep(.auth-image) { height: 77px; border-radius: 10px; }
.mini-flow { display: flex; align-items: center; justify-content: space-between; margin: 18px 0 6px; }
.fstep { display: flex; flex-direction: column; align-items: center; gap: 5px; flex: 1; position: relative; }
.fstep::before { content: ""; position: absolute; top: 4px; left: 50%; width: 100%; height: 1px; background: var(--line); }
.fstep:last-child::before { display: none; }
.fstep .dot { width: 9px; height: 9px; border-radius: 50%; background: #e2ded1; z-index: 1; }
.fstep.done .dot { background: var(--brand-500); }
.fstep.current .dot { background: var(--brand-800); box-shadow: 0 0 0 3px rgba(31, 122, 90, 0.15); }
.fstep .label { font-size: 10.5px; color: var(--muted); }
.fstep.done .label { color: var(--brand-700); }
.work-area { margin-top: 16px; padding-top: 14px; border-top: 1px dashed var(--line); }
.dl { display: block; font-size: 12.5px; font-weight: 600; margin-bottom: 7px; }
@media (max-width: 1180px) { .work-grid { grid-template-columns: 1fr; } .right { position: static; } }
</style>
