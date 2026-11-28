<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">客服工作台</h2>
        <p class="section-sub">接入客户咨询，必要时在获得明确授权后代客户完成操作。</p>
      </div>
      <button class="btn btn-primary btn-sm" @click="openOperation">
        <AppIcon name="shield" :size="14" /> 发起代客操作
      </button>
    </div>

    <div class="desk-grid mt-20">
      <aside class="card list">
        <div class="tabs">
          <button v-for="tab in tabs" :key="tab.value" :class="{ active: status === tab.value }" @click="changeTab(tab.value)">
            {{ tab.label }}
          </button>
        </div>
        <div class="sessions mt-12">
          <div
            v-for="item in sessions"
            :key="item.id"
            class="session"
            :class="{ active: item.id === activeId }"
            @click="loadDetail(item.id)"
          >
            <div class="between">
              <b class="t">{{ item.customer_name }}</b>
              <span class="pill" :class="item.status === 'closed' ? 'gray' : item.status === 'active' ? 'green' : 'amber'">
                {{ item.status_label }}
              </span>
            </div>
            <div class="subject">{{ item.subject }}</div>
            <div class="p">{{ item.last_message }}</div>
            <div class="small muted mt-4">{{ formatDate(item.updated_at) }}</div>
          </div>
          <EmptyState v-if="!sessions.length" icon="headset" title="暂无会话" text="客户发起咨询后会出现在这里" />
        </div>
      </aside>

      <section class="card chat">
        <template v-if="detail">
          <header class="chat-head">
            <div class="row gap-10">
              <div class="avatar light">{{ detail.customer_name.slice(-2) }}</div>
              <div>
                <b>{{ detail.customer_name }} · {{ detail.subject }}</b>
                <p>
                  会话 #{{ detail.id }}
                  <span v-if="detail.support_name"> · 客服 {{ detail.support_name }}</span>
                </p>
              </div>
            </div>
            <div class="row gap-8">
              <button v-if="detail.status === 'queued'" class="btn btn-primary btn-sm" @click="claim">接入会话</button>
              <button class="btn btn-ghost btn-sm" @click="openOperation">代客操作</button>
              <button v-if="detail.status !== 'closed'" class="btn btn-ghost btn-sm" @click="closeSession">结束</button>
            </div>
          </header>

          <div ref="scrollRef" class="messages">
            <div v-for="message in detail.messages" :key="message.id" class="msg" :class="{ me: message.sender_role !== 'student' }">
              <div class="avatar sm" :class="{ light: message.sender_role === 'student' }">
                {{ message.sender_name?.slice(-2) || '客' }}
              </div>
              <div class="bubble-wrap">
                <div class="who">{{ message.sender_name }} · {{ formatTime(message.created_at) }}</div>
                <div class="bubble">{{ message.content }}</div>
              </div>
            </div>
          </div>

          <div v-if="detail.status !== 'closed'" class="composer">
            <textarea v-model="input" rows="1" placeholder="回复客户，Enter 发送…" @keydown.enter.exact.prevent="send"></textarea>
            <button class="btn btn-primary" :disabled="!input.trim()" @click="send">发送</button>
          </div>
          <div v-else class="closed-tip">会话已结束</div>
        </template>
        <EmptyState v-else icon="message" title="选择一条会话" text="右侧将展示客户咨询内容" />
      </section>
    </div>

    <!-- 代客操作申请 -->
    <el-dialog v-model="opDialog" title="发起代客操作申请" width="560px">
      <div class="notice">
        代客操作必须经客户明确授权，授权仅对本次操作有效（30 分钟内），执行后立即失效。
      </div>
      <div class="form-grid mt-16">
        <div class="field">
          <label>客户</label>
          <el-input v-model="opForm.customer_username" placeholder="客户账号" :disabled="Boolean(opForm.customer_id)" />
        </div>
        <div class="field">
          <label>操作类型</label>
          <el-select v-model="opForm.operation_type" style="width: 100%" @change="onTypeChange">
            <el-option label="协助提交报修" value="create_repair" />
            <el-option label="协助修改工单" value="update_order" />
            <el-option label="协助补充信息" value="supplement_order" />
            <el-option label="协助查询工单" value="query_order" />
          </el-select>
        </div>

        <div v-if="opForm.operation_type !== 'create_repair'" class="field full">
          <label>工单编号</label>
          <el-input v-model="opForm.order_no" placeholder="例如 WX202611280001" />
          <div class="hint">仅能操作该客户名下的工单，系统会校验归属。</div>
        </div>

        <template v-if="opForm.operation_type === 'create_repair'">
          <div class="field">
            <label>报修楼栋</label>
            <el-input v-model="opForm.params.building" placeholder="例如 学生公寓6栋" />
          </div>
          <div class="field">
            <label>楼层 / 房间</label>
            <div class="row gap-8">
              <el-input v-model="opForm.params.floor" placeholder="楼层" style="width: 40%" />
              <el-input v-model="opForm.params.room" placeholder="房间" />
            </div>
          </div>
          <div class="field">
            <label>故障分类</label>
            <el-select v-model="opForm.params.fault_category" style="width: 100%">
              <el-option v-for="item in categories" :key="item" :label="item" :value="item" />
            </el-select>
          </div>
          <div class="field">
            <label>紧急程度</label>
            <el-select v-model="opForm.params.urgency" style="width: 100%">
              <el-option label="一般" value="low" />
              <el-option label="较急" value="normal" />
              <el-option label="紧急" value="urgent" />
            </el-select>
          </div>
          <div class="field full">
            <label>故障描述</label>
            <el-input v-model="opForm.params.fault_description" type="textarea" :rows="2" maxlength="500" />
          </div>
        </template>

        <template v-else-if="opForm.operation_type === 'update_order'">
          <div class="field full">
            <label>新的故障描述（选填）</label>
            <el-input v-model="opForm.params.fault_description" type="textarea" :rows="2" />
          </div>
          <div class="field">
            <label>紧急程度（选填）</label>
            <el-select v-model="opForm.params.urgency" clearable style="width: 100%">
              <el-option label="一般" value="low" />
              <el-option label="较急" value="normal" />
              <el-option label="紧急" value="urgent" />
            </el-select>
          </div>
        </template>

        <template v-else-if="opForm.operation_type === 'supplement_order'">
          <div class="field full">
            <label>补充说明</label>
            <el-input v-model="opForm.params.content" type="textarea" :rows="2" placeholder="客户口述的补充信息" />
          </div>
        </template>

        <div class="field full">
          <label>申请原因</label>
          <el-input v-model="opForm.reason" type="textarea" :rows="2" maxlength="200" placeholder="例如：客户不熟悉表单，电话授权协助提交" />
        </div>
      </div>
      <template #footer>
        <button class="btn btn-ghost btn-sm" @click="opDialog = false">取消</button>
        <button class="btn btn-primary btn-sm" :disabled="creatingOp" @click="submitOperation">
          {{ creatingOp ? '提交中…' : '提交申请，等待客户授权' }}
        </button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../../utils/request'
import { formatDate, formatTime } from '../../utils/format'
import AppIcon from '../../components/AppIcon.vue'
import EmptyState from '../../components/EmptyState.vue'

const tabs = [
  { label: '排队中', value: 'queued' },
  { label: '沟通中', value: 'active' },
  { label: '已结束', value: 'closed' },
  { label: '全部', value: '' },
]
const status = ref('queued')
const sessions = ref([])
const detail = ref(null)
const activeId = ref(null)
const input = ref('')
const scrollRef = ref(null)
const opDialog = ref(false)
const creatingOp = ref(false)
const categories = ['照明故障', '供水故障', '门窗故障', '电器故障', '网络故障', '空调故障', '课桌椅故障', '其他设施故障']
const opForm = reactive({
  customer_id: null,
  customer_username: '',
  operation_type: 'create_repair',
  order_no: '',
  reason: '',
  params: { building: '', floor: '', room: '', fault_category: '供水故障', urgency: 'normal', fault_description: '' },
})
let timer = null

async function loadSessions() {
  sessions.value = await http.get('/support/sessions', { params: { status: status.value || undefined } })
}

async function loadDetail(id) {
  activeId.value = id
  detail.value = await http.get(`/support/sessions/${id}`)
  setTimeout(() => {
    if (scrollRef.value) scrollRef.value.scrollTop = scrollRef.value.scrollHeight
  }, 30)
}

function changeTab(value) {
  status.value = value
  detail.value = null
  activeId.value = null
  loadSessions()
}

async function claim() {
  await http.post(`/support/sessions/${detail.value.id}/claim`)
  ElMessage.success('已接入会话')
  await loadSessions()
  await loadDetail(detail.value.id)
}

async function send() {
  const content = input.value.trim()
  if (!content) return
  input.value = ''
  await http.post(`/support/sessions/${activeId.value}/messages`, { content })
  await loadDetail(activeId.value)
  await loadSessions()
}

async function closeSession() {
  try {
    await ElMessageBox.confirm('确定结束该会话吗？', '结束会话', { type: 'warning' })
  } catch {
    return
  }
  await http.post(`/support/sessions/${activeId.value}/close`)
  await loadSessions()
  await loadDetail(activeId.value)
}

function openOperation() {
  if (!detail.value) return ElMessage.info('请先选择一位客户会话')
  Object.assign(opForm, {
    customer_id: detail.value.customer_id,
    customer_username: detail.value.customer_name,
    operation_type: 'create_repair',
    order_no: '',
    reason: '',
    params: { building: '', floor: '', room: '', fault_category: '供水故障', urgency: 'normal', fault_description: '' },
  })
  opDialog.value = true
}

function onTypeChange() {
  opForm.order_no = ''
}

async function submitOperation() {
  if (opForm.reason.trim().length < 4) return ElMessage.warning('请填写申请原因')
  const params = { ...opForm.params }
  if (opForm.order_no) params.order_no = opForm.order_no.trim()
  if (opForm.operation_type !== 'create_repair' && !params.order_no) {
    return ElMessage.warning('请填写工单编号')
  }
  creatingOp.value = true
  try {
    const data = await http.post('/operation-requests', {
      customer_id: opForm.customer_id,
      operation_type: opForm.operation_type,
      reason: opForm.reason.trim(),
      params,
    })
    ElMessage.success(`申请 ${data.request_no} 已提交，等待客户授权`)
    opDialog.value = false
  } finally {
    creatingOp.value = false
  }
}

onMounted(async () => {
  await loadSessions()
  if (sessions.value.length) await loadDetail(sessions.value[0].id)
  timer = setInterval(async () => {
    await loadSessions()
    if (activeId.value) {
      const previousCount = detail.value?.messages?.length || 0
      const data = await http.get(`/support/sessions/${activeId.value}`)
      if (data.messages.length !== previousCount) {
        detail.value = data
        setTimeout(() => {
          if (scrollRef.value) scrollRef.value.scrollTop = scrollRef.value.scrollHeight
        }, 30)
      }
    }
  }, 6000)
})
onBeforeUnmount(() => clearInterval(timer))
</script>

<style scoped>
.desk-grid { display: grid; grid-template-columns: 300px minmax(0, 1fr); gap: 16px; height: calc(100vh - 210px); min-height: 540px; }
.list { overflow-y: auto; padding: 14px; }
.tabs { display: flex; gap: 2px; flex-wrap: wrap; }
.tabs button { border: 0; background: transparent; font-size: 12px; color: var(--muted); padding: 5px 9px; border-radius: 7px; cursor: pointer; }
.tabs button.active { background: var(--brand-50); color: var(--brand-700); font-weight: 600; }
.session { padding: 11px; border-radius: 11px; cursor: pointer; margin-bottom: 6px; border: 1px solid transparent; }
.session:hover { background: #fbfaf5; }
.session.active { background: var(--brand-50); border-color: var(--brand-100); }
.session .t { font-size: 13px; }
.session .subject { font-size: 12px; font-weight: 600; margin-top: 4px; }
.session .p { font-size: 11.5px; color: var(--muted); margin-top: 3px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.chat { display: flex; flex-direction: column; padding: 0; overflow: hidden; }
.chat-head { display: flex; align-items: center; justify-content: space-between; padding: 14px 18px; border-bottom: 1px solid var(--line-soft); gap: 10px; flex-wrap: wrap; }
.chat-head b { font-size: 13.5px; }
.chat-head p { font-size: 11px; color: var(--muted); margin-top: 2px; }
.messages { flex: 1; overflow-y: auto; padding: 18px; background: #fdfcf8; }
.msg { display: flex; gap: 9px; margin-bottom: 16px; }
.msg.me { flex-direction: row-reverse; }
.bubble-wrap { max-width: 72%; }
.msg.me .bubble-wrap { display: flex; flex-direction: column; align-items: flex-end; }
.who { font-size: 10.5px; color: var(--muted-2); margin-bottom: 4px; }
.bubble { background: #fff; border: 1px solid var(--line-soft); padding: 10px 13px; border-radius: 13px; font-size: 13px; line-height: 1.7; white-space: pre-wrap; }
.msg.me .bubble { background: var(--brand-800); color: #fff; border-color: transparent; }
.composer { display: flex; gap: 8px; padding: 12px 16px; border-top: 1px solid var(--line-soft); background: #fff; }
.composer textarea { flex: 1; resize: none; border: 1px solid var(--line); border-radius: 11px; padding: 10px 12px; font-size: 13px; font-family: inherit; outline: none; }
.closed-tip { padding: 14px; text-align: center; font-size: 12px; color: var(--muted); border-top: 1px solid var(--line-soft); }
</style>
