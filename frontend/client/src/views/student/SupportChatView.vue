<template>
  <div>
    <div class="between">
      <div>
        <h2 class="section-title">人工客服</h2>
        <p class="section-sub">智能客服无法解决时，可以申请人工协助；客服可代你完成报修，但需要你授权。</p>
      </div>
      <button class="btn btn-primary btn-sm" @click="createDialog = true">
        <AppIcon name="plus" :size="14" /> 发起咨询
      </button>
    </div>

    <div class="support-grid mt-20">
      <aside class="card list">
        <div class="card-title">我的咨询</div>
        <div class="sessions mt-12">
          <div
            v-for="item in sessions"
            :key="item.id"
            class="session"
            :class="{ active: item.id === activeId }"
            @click="loadDetail(item.id)"
          >
            <div class="t">{{ item.subject }}</div>
            <div class="p">{{ item.last_message }}</div>
            <div class="row between mt-4">
              <span class="pill" :class="item.status === 'closed' ? 'gray' : item.status === 'active' ? 'green' : 'amber'">
                {{ item.status_label }}
              </span>
              <span class="small muted">{{ formatDate(item.updated_at) }}</span>
            </div>
          </div>
          <EmptyState v-if="!sessions.length" icon="headset" title="暂无咨询" text="点击右上角「发起咨询」" />
        </div>
      </aside>

      <section class="card chat">
        <template v-if="detail">
          <header class="chat-head">
            <div class="row gap-10">
              <div class="bot"><AppIcon name="headset" :size="18" /></div>
              <div>
                <b>{{ detail.subject }}</b>
                <p>{{ detail.support_name ? `客服 ${detail.support_name} 为你服务` : '等待客服接入' }}</p>
              </div>
            </div>
            <button v-if="detail.status !== 'closed'" class="btn btn-ghost btn-sm" @click="closeSession">结束会话</button>
          </header>

          <div ref="scrollRef" class="messages">
            <div v-for="message in detail.messages" :key="message.id" class="msg" :class="{ me: message.sender_role === 'student' }">
              <div class="avatar sm" :class="{ 'light': message.sender_role !== 'student' }">
                {{ message.sender_name?.slice(-2) || '客' }}
              </div>
              <div class="bubble-wrap">
                <div class="who">{{ message.sender_name }} · {{ formatTime(message.created_at) }}</div>
                <div class="bubble">{{ message.content }}</div>
              </div>
            </div>
          </div>

          <div v-if="detail.status !== 'closed'" class="composer">
            <textarea v-model="input" rows="1" placeholder="描述你的问题…" @keydown.enter.exact.prevent="send"></textarea>
            <button class="btn btn-primary" :disabled="!input.trim()" @click="send">发送</button>
          </div>
          <div v-else class="closed-tip">会话已结束，如有新问题请重新发起咨询。</div>
        </template>
        <EmptyState v-else icon="message" title="选择一条咨询查看对话" text="客服回复后会在消息通知提醒你" />
      </section>
    </div>

    <el-dialog v-model="createDialog" title="发起人工咨询" width="460px">
      <div class="field">
        <label>问题标题</label>
        <el-input v-model="form.subject" maxlength="40" placeholder="例如：报修提交失败" />
      </div>
      <div class="field mt-12">
        <label>问题描述</label>
        <el-input v-model="form.message" type="textarea" :rows="4" maxlength="500" show-word-limit placeholder="描述你遇到的问题，客服接入后会回复你" />
      </div>
      <template #footer>
        <button class="btn btn-ghost btn-sm" @click="createDialog = false">取消</button>
        <button class="btn btn-primary btn-sm" :disabled="creating" @click="createSession">提交</button>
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

const sessions = ref([])
const detail = ref(null)
const activeId = ref(null)
const input = ref('')
const createDialog = ref(false)
const creating = ref(false)
const scrollRef = ref(null)
const form = reactive({ subject: '', message: '' })
let timer = null

async function loadSessions() {
  sessions.value = await http.get('/support/sessions')
}

async function loadDetail(id) {
  activeId.value = id
  detail.value = await http.get(`/support/sessions/${id}`)
  setTimeout(() => {
    if (scrollRef.value) scrollRef.value.scrollTop = scrollRef.value.scrollHeight
  }, 30)
}

async function createSession() {
  if (form.subject.trim().length < 2 || form.message.trim().length < 2) {
    return ElMessage.warning('请填写标题与问题描述')
  }
  creating.value = true
  try {
    const session = await http.post('/support/sessions', {
      subject: form.subject.trim(),
      message: form.message.trim(),
    })
    createDialog.value = false
    form.subject = ''
    form.message = ''
    await loadSessions()
    await loadDetail(session.id)
    ElMessage.success('已提交，等待客服接入')
  } finally {
    creating.value = false
  }
}

async function send() {
  const content = input.value.trim()
  if (!content) return
  input.value = ''
  await http.post(`/support/sessions/${activeId.value}/messages`, { content })
  await loadDetail(activeId.value)
}

async function closeSession() {
  try {
    await ElMessageBox.confirm('结束后客服将无法继续回复，确定结束吗？', '结束会话', { type: 'warning' })
  } catch {
    return
  }
  await http.post(`/support/sessions/${activeId.value}/close`)
  await loadSessions()
  await loadDetail(activeId.value)
}

onMounted(async () => {
  await loadSessions()
  if (sessions.value.length) await loadDetail(sessions.value[0].id)
  timer = setInterval(async () => {
    if (!activeId.value) return
    const current = detail.value
    await loadDetail(activeId.value)
    if (current?.status === 'queued' && detail.value?.status === 'active') loadSessions()
  }, 6000)
})
onBeforeUnmount(() => clearInterval(timer))
</script>

<style scoped>
.support-grid { display: grid; grid-template-columns: 280px minmax(0, 1fr); gap: 16px; height: calc(100vh - 220px); min-height: 520px; }
.list { overflow-y: auto; }
.session { padding: 11px; border-radius: 11px; cursor: pointer; margin-bottom: 6px; border: 1px solid transparent; }
.session:hover { background: #fbfaf5; }
.session.active { background: var(--brand-50); border-color: var(--brand-100); }
.session .t { font-size: 13px; font-weight: 600; }
.session .p { font-size: 11.5px; color: var(--muted); margin-top: 3px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.chat { display: flex; flex-direction: column; padding: 0; overflow: hidden; }
.chat-head { display: flex; align-items: center; justify-content: space-between; padding: 14px 18px; border-bottom: 1px solid var(--line-soft); }
.bot { width: 36px; height: 36px; border-radius: 11px; background: var(--brand-800); color: #9fe0c2; display: grid; place-items: center; }
.chat-head b { font-size: 13.5px; }
.chat-head p { font-size: 11px; color: var(--muted); margin-top: 2px; }
.messages { flex: 1; overflow-y: auto; padding: 18px; background: #fdfcf8; }
.msg { display: flex; gap: 9px; margin-bottom: 16px; }
.msg.me { flex-direction: row-reverse; }
.bubble-wrap { max-width: 74%; }
.msg.me .bubble-wrap { display: flex; flex-direction: column; align-items: flex-end; }
.who { font-size: 10.5px; color: var(--muted-2); margin-bottom: 4px; }
.bubble { background: #fff; border: 1px solid var(--line-soft); padding: 10px 13px; border-radius: 13px; font-size: 13px; line-height: 1.7; white-space: pre-wrap; }
.msg.me .bubble { background: var(--brand-800); color: #fff; border-color: transparent; }
.composer { display: flex; gap: 8px; padding: 12px 16px; border-top: 1px solid var(--line-soft); background: #fff; }
.composer textarea { flex: 1; resize: none; border: 1px solid var(--line); border-radius: 11px; padding: 10px 12px; font-size: 13px; font-family: inherit; outline: none; }
.closed-tip { padding: 14px; text-align: center; font-size: 12px; color: var(--muted); border-top: 1px solid var(--line-soft); }
</style>
