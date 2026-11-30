<template>
  <div class="chat-page">
    <!-- 历史会话 -->
    <aside class="history card">
      <button class="btn btn-primary btn-block" @click="newSession">
        <AppIcon name="plus" :size="15" /> 新会话
      </button>
      <div class="history-title">历史会话</div>
      <div class="history-list">
        <div
          v-for="item in sessions"
          :key="item.session_id"
          class="history-item"
          :class="{ active: item.session_id === sessionId }"
          @click="loadSession(item.session_id)"
        >
          <div class="t">{{ item.title }}</div>
          <div class="p">{{ item.last_message }}</div>
        </div>
        <div v-if="!sessions.length" class="small muted" style="padding: 10px 6px">还没有历史会话</div>
      </div>
    </aside>

    <!-- 对话区 -->
    <section class="chat card">
      <header class="chat-head">
        <div class="row gap-10">
          <div class="bot"><AppIcon name="sparkles" :size="19" /></div>
          <div>
            <b>智能客服 · 小维</b>
            <p>LangGraph 驱动的校园维修助手</p>
          </div>
        </div>
        <div class="row gap-8">
          <button v-if="isStudent" class="btn btn-ghost btn-sm" @click="handoff">转人工客服</button>
          <button class="btn btn-soft btn-sm" @click="newSession">新会话</button>
        </div>
      </header>

      <div ref="scrollRef" class="messages">
        <div v-if="!messages.length" class="welcome">
          <div class="welcome-bot"><AppIcon name="sparkles" :size="26" /></div>
          <h3>你好，我是小维</h3>
          <p>{{ welcomeText }}</p>
          <div class="samples">
            <button v-for="sample in samples" :key="sample" @click="fillInput(sample)">{{ sample }}</button>
          </div>
        </div>

        <div v-for="message in messages" :key="message.id" class="msg" :class="message.role">
          <div v-if="message.role !== 'user'" class="avatar sm bot-avatar"><AppIcon name="sparkles" :size="14" /></div>
          <div class="bubble-wrap">
            <div class="bubble" v-html="renderText(message.content)"></div>

            <!-- 报修确认卡片 -->
            <div v-if="message.payload?.draft && message.payload?.info?.stage === 'confirm'" class="confirm-card">
              <div class="cc-head">报修信息确认</div>
              <div class="cc-grid">
                <div><label>故障分类</label><b>{{ message.payload.draft.fault_category || '—' }}</b></div>
                <div><label>位置</label><b>{{ message.payload.draft.building }} {{ message.payload.draft.room }}</b></div>
                <div><label>设施</label><b>{{ message.payload.draft.facility_name || '未指定' }}</b></div>
                <div><label>楼层</label><b>{{ message.payload.draft.floor || '—' }} 层</b></div>
                <div class="full"><label>故障描述</label><b>{{ message.payload.draft.fault_description }}</b></div>
                <div><label>紧急程度</label><b>{{ urgencyLabel(message.payload.draft.urgency) }}</b></div>
                <div v-if="message.payload.draft.suggestion" class="full">
                  <label>安全建议</label><b class="tip">{{ message.payload.draft.suggestion }}</b>
                </div>
              </div>
              <div v-if="isStudent" class="cc-actions">
                <button class="btn btn-primary btn-sm" :disabled="confirming" @click="confirmRepair(message)">
                  {{ confirming ? '提交中…' : '确认提交' }}
                </button>
                <button class="btn btn-ghost btn-sm" @click="fillInput('我想修改一下报修信息：')">修改信息</button>
              </div>
              <div v-else class="cc-note">
                <span>当前账号为{{ roleLabel }}，没有报修权限。请使用学生账号体验智能报修；维修人员可使用工单查询与知识问答。</span>
                <button class="btn btn-ghost btn-sm" @click="switchAccount">切换学生账号</button>
              </div>
            </div>

            <!-- 人工客服会话 -->
            <div v-if="message.payload?.support_session_id" class="created-card">
              <AppIcon name="headset" :size="16" />
              <span>人工客服申请已提交，等待接入</span>
              <button class="link" @click="$router.push('/support-chat')">进入对话</button>
            </div>

            <!-- 已创建工单 -->
            <div v-if="message.payload?.order_no" class="created-card">
              <AppIcon name="check" :size="16" />
              <span>工单已创建：<b class="mono">{{ message.payload.order_no }}</b></span>
              <button class="link" @click="$router.push(`/orders/${message.payload.order_id}`)">查看</button>
            </div>

            <div class="time">{{ formatTime(message.created_at) }}</div>
          </div>
        </div>

        <div v-if="sending" class="msg assistant">
          <div class="avatar sm bot-avatar"><AppIcon name="sparkles" :size="14" /></div>
          <div class="bubble typing"><i></i><i></i><i></i></div>
        </div>
      </div>

      <div v-if="visibleQuickReplies.length" class="quick">
        <button v-for="reply in visibleQuickReplies" :key="reply" @click="sendMessage(reply)">{{ reply }}</button>
      </div>

      <div v-if="pendingImages.length" class="attachments">
        <div v-for="id in pendingImages" :key="id" class="att">
          <AuthImage :id="id" />
          <span class="x" @click="pendingImages = pendingImages.filter((item) => item !== id)">×</span>
        </div>
      </div>

      <div class="composer">
        <button class="attach" title="上传现场照片" @click="pickImage"><AppIcon name="imageplus" :size="18" /></button>
        <input ref="fileRef" type="file" accept="image/jpeg,image/png,image/webp" hidden @change="onFile" />
        <textarea
          v-model="input"
          rows="1"
          placeholder="描述故障或询问工单进度，Enter 发送 / Shift+Enter 换行"
          @keydown.enter.exact.prevent="sendMessage()"
        ></textarea>
        <button class="btn btn-primary send" :disabled="sending || !input.trim()" @click="sendMessage()">
          发送 <AppIcon name="send" :size="14" />
        </button>
      </div>

      <div class="steps">
        <template v-for="(step, index) in flowSteps" :key="step">
          <span class="step" :class="stepClass(index)">{{ step }}</span>
          <span v-if="index < flowSteps.length - 1" class="arrow">→</span>
        </template>
      </div>
    </section>

    <!-- 信息提取面板 -->
    <aside class="insight card">
      <div class="card-title">信息提取</div>

      <div class="block">
        <label>意图识别</label>
        <div class="pill green">{{ info?.intent_label || '等待输入' }}</div>
      </div>

      <div class="block">
        <label>信息完整度</label>
        <div class="complete">
          <div class="ring-wrap">
            <svg viewBox="0 0 96 96">
              <circle cx="48" cy="48" r="40" fill="none" stroke="#eeebe1" stroke-width="8" />
              <circle
                cx="48" cy="48" r="40" fill="none" stroke="#1f7a5a" stroke-width="8"
                stroke-linecap="round"
                :stroke-dasharray="`${(completion / 100) * 251.2} 251.2`"
                transform="rotate(-90 48 48)"
              />
            </svg>
            <b>{{ completion }}%</b>
          </div>
          <div v-if="info?.missing_fields?.length" class="missing">
            <div class="small muted">待补充</div>
            <div class="row gap-4 wrap mt-4">
              <span v-for="field in info.missing_fields" :key="field" class="tag">{{ field }}</span>
            </div>
          </div>
          <div v-else-if="info?.intent === 'repair' && isStudent" class="missing">
            <div class="small muted">信息已完整，可以提交</div>
          </div>
          <div v-else-if="info?.intent === 'repair'" class="missing">
            <div class="small muted">当前账号仅支持查询与知识问答</div>
          </div>
          <div v-else class="missing">
            <div class="small muted">{{ info ? '当前意图无需填写报修信息' : '开始对话后显示' }}</div>
          </div>
        </div>
      </div>

      <div class="block">
        <label>故障分类</label>
        <div class="pill" :class="info?.fault_category ? 'green' : 'gray'">
          {{ info?.fault_category || '待识别' }}
        </div>
      </div>

      <div class="block">
        <label>位置</label>
        <div class="small">{{ info?.location || '—' }}</div>
      </div>

      <div class="block">
        <label>安全建议</label>
        <p class="suggestion">{{ info?.suggestion || '描述故障后，小维会给出对应的安全提示。' }}</p>
      </div>

      <div v-if="info?.knowledge?.length" class="block">
        <label>知识库命中</label>
        <div v-for="item in info.knowledge" :key="item.title" class="knowledge">
          <b>{{ item.title }}</b>
          <p>{{ item.content }}</p>
        </div>
      </div>

      <div class="insight-foot">
        模型输出仅作建议，提交前请核对信息。工单审核与派单仍由管理员负责。
      </div>
    </aside>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../../utils/request'
import { formatTime } from '../../utils/format'
import { ROLE_LABELS } from '../../utils/enums'
import { useAuthStore } from '../../stores/auth'
import AppIcon from '../../components/AppIcon.vue'
import AuthImage from '../../components/AuthImage.vue'

const router = useRouter()
const auth = useAuthStore()
const isStudent = computed(() => auth.role === 'student')
const roleLabel = computed(() => ROLE_LABELS[auth.role] || '当前角色')
const sessions = ref([])
const sessionId = ref('')
const messages = ref([])
const input = ref('')
const sending = ref(false)
const confirming = ref(false)
const info = ref(null)
const quickReplies = ref([])
const pendingImages = ref([])
const scrollRef = ref(null)
const fileRef = ref(null)

const welcomeText = computed(() => {
  if (auth.role === 'repairer') {
    return '我可以帮你查看名下的维修任务、说明处理流程与维修知识；新的派单会通过站内通知提醒你。'
  }
  if (auth.role === 'support') {
    return '把工单编号发给我，我可以帮你查询进度；代客户操作请在客服工作台发起授权申请。'
  }
  return '描述你遇到的设施故障，我帮你整理报修信息；也可以问我工单进度和维修流程。'
})
const samples = computed(() => {
  if (auth.role === 'repairer') return ['我的任务有哪些', '维修流程是怎样的', '水龙头漏水怎么处理']
  if (auth.role === 'support') return ['怎么查询工单进度', '代客操作怎么授权', '报修流程是怎样的']
  return ['宿舍水龙头一直漏水怎么报修', '我的报修到哪一步了', '报修流程是怎样的']
})
const flowSteps = ['意图识别', '信息补全', '故障分类', '用户确认']

const completion = computed(() => info.value?.completion || 0)
const visibleQuickReplies = computed(() =>
  isStudent.value ? quickReplies.value : quickReplies.value.filter((item) => item !== '确认提交'),
)

const stageIndex = computed(() => {
  if (!info.value) return -1
  if (info.value.intent !== 'repair') return 0
  if (info.value.stage === 'confirm') return 3
  if (info.value.stage === 'collecting') return 1
  if (info.value.fault_category) return 2
  return 1
})

function stepClass(index) {
  if (stageIndex.value > index) return 'done'
  if (stageIndex.value === index) return 'active'
  return ''
}

function urgencyLabel(value) {
  return { low: '一般', normal: '较急', urgent: '紧急' }[value] || '较急'
}

function renderText(text) {
  return String(text || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/\n/g, '<br />')
}

function fillInput(text) {
  input.value = text
}

async function scrollToBottom() {
  await nextTick()
  if (scrollRef.value) scrollRef.value.scrollTop = scrollRef.value.scrollHeight
}

async function loadSessions() {
  sessions.value = await http.get('/agent/sessions')
}

async function newSession() {
  sessionId.value = ''
  messages.value = []
  info.value = null
  quickReplies.value = []
  pendingImages.value = []
}

async function loadSession(id) {
  sessionId.value = id
  messages.value = await http.get(`/agent/sessions/${id}`)
  const last = [...messages.value].reverse().find((item) => item.payload?.info)
  if (last?.payload) {
    info.value = last.payload.info
    quickReplies.value = last.payload.quick_replies || []
  }
  scrollToBottom()
}

async function sendMessage(text) {
  const content = (text ?? input.value).trim()
  if (!content || sending.value) return
  if (content === '进入人工客服') {
    router.push('/support-chat')
    return
  }
  input.value = ''
  quickReplies.value = []
  messages.value.push({
    id: `local-${Date.now()}`,
    role: 'user',
    content,
    created_at: new Date().toISOString(),
  })
  sending.value = true
  scrollToBottom()
  try {
    const payload = { message: content }
    if (sessionId.value) payload.session_id = sessionId.value
    const data = await http.post('/agent/chat', payload)
    sessionId.value = data.session_id
    messages.value.push({
      id: `bot-${Date.now()}`,
      role: 'assistant',
      content: data.reply,
      payload: {
        info: data.info,
        draft: data.draft,
        quick_replies: data.quick_replies,
        handoff: data.info.stage === 'handoff',
        support_session_id: data.support_session_id,
      },
      created_at: new Date().toISOString(),
    })
    info.value = data.info
    quickReplies.value = data.quick_replies || []
    if (data.draft && data.info.stage === 'confirm') {
      pendingImages.value = pendingImages.value.slice(0, 6)
    }
    await loadSessions()
    scrollToBottom()
  } catch (err) {
    ElMessage.error(err.message || '发送失败')
  } finally {
    sending.value = false
  }
}

async function confirmRepair(message) {
  if (!isStudent.value) {
    ElMessage.warning(`当前是${roleLabel.value}账号，无法提交报修`)
    return
  }
  confirming.value = true
  try {
    const draft = { ...message.payload.draft, images: pendingImages.value }
    const data = await http.post('/agent/repair/confirm', {
      session_id: sessionId.value || null,
      draft,
    })
    pendingImages.value = []
    message.payload = { ...message.payload, order_no: data.order_no, order_id: data.order_id }
    info.value = { ...(info.value || {}), stage: 'created' }
    ElMessage.success(`工单 ${data.order_no} 已提交`)
    if (sessionId.value) await loadSession(sessionId.value)
    scrollToBottom()
  } catch (err) {
    if (err.code === 40001) ElMessage.warning('请先补全报修信息')
  } finally {
    confirming.value = false
  }
}

async function switchAccount() {
  await auth.logout()
  router.replace('/login')
}

async function handoff() {
  if (!isStudent.value) {
    ElMessage.warning('人工客服面向学生客户，维修人员请在工单中处理任务')
    return
  }
  try {
    const { value } = await ElMessageBox.prompt('简单说明你遇到的问题，客服接入后会在这里回复你。', '转人工客服', {
      confirmButtonText: '提交',
      cancelButtonText: '取消',
      inputPlaceholder: '例如：报修页面提交失败',
      inputValidator: (text) => (text && text.trim().length >= 2 ? true : '请填写问题描述'),
    })
    await http.post('/support/sessions', { subject: value.slice(0, 40), message: value })
    ElMessage.success('已提交人工客服申请')
    router.push('/support-chat')
  } catch {
    /* 用户取消 */
  }
}

function pickImage() {
  fileRef.value?.click()
}

async function onFile(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    return ElMessage.warning('仅支持 JPG / PNG / WEBP 图片')
  }
  if (file.size > 5 * 1024 * 1024) return ElMessage.warning('图片不能超过 5MB')
  if (pendingImages.value.length >= 6) return ElMessage.warning('最多上传 6 张')
  const form = new FormData()
  form.append('file', file)
  const data = await http.post('/files', form)
  pendingImages.value.push(data.id)
}

onMounted(async () => {
  await loadSessions()
  if (sessions.value.length) await loadSession(sessions.value[0].session_id)
})
</script>

<style scoped>
.chat-page { display: grid; grid-template-columns: 220px minmax(0, 1fr) 280px; gap: 14px; height: calc(100vh - 140px); min-height: 620px; }
.history { padding: 14px; display: flex; flex-direction: column; overflow: hidden; }
.history-title { font-size: 12px; color: var(--muted); margin: 16px 4px 8px; }
.history-list { flex: 1; overflow-y: auto; }
.history-item { padding: 10px; border-radius: 10px; cursor: pointer; margin-bottom: 4px; }
.history-item:hover { background: #f8f6ef; }
.history-item.active { background: var(--brand-50); }
.history-item .t { font-size: 12.5px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.history-item .p { font-size: 11px; color: var(--muted); margin-top: 3px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

.chat { display: flex; flex-direction: column; padding: 0; overflow: hidden; }
.chat-head { display: flex; align-items: center; justify-content: space-between; padding: 14px 18px; border-bottom: 1px solid var(--line-soft); }
.bot { width: 38px; height: 38px; border-radius: 12px; background: var(--brand-800); color: #9fe0c2; display: grid; place-items: center; }
.chat-head b { font-size: 14px; }
.chat-head p { font-size: 11px; color: var(--muted); margin-top: 2px; }
.messages { flex: 1; overflow-y: auto; padding: 20px; background: #fdfcf8; }
.welcome { text-align: center; margin: 40px auto; max-width: 420px; }
.welcome-bot { width: 58px; height: 58px; border-radius: 18px; background: var(--brand-800); color: #9fe0c2; display: grid; place-items: center; margin: 0 auto 14px; }
.welcome h3 { font-size: 18px; }
.welcome p { color: var(--muted); font-size: 12.5px; margin-top: 8px; line-height: 1.7; }
.samples { display: flex; flex-direction: column; gap: 8px; margin-top: 18px; }
.samples button { border: 1px solid var(--line); background: #fff; border-radius: 10px; padding: 9px 12px; text-align: left; font-size: 12.5px; color: var(--ink-2); cursor: pointer; }
.samples button:hover { border-color: var(--brand); color: var(--brand-700); }

.msg { display: flex; gap: 8px; margin-bottom: 16px; }
.msg.user { flex-direction: row-reverse; }
.bot-avatar { background: var(--brand-800); color: #9fe0c2; }
.bubble-wrap { max-width: 76%; }
.msg.user .bubble-wrap { display: flex; flex-direction: column; align-items: flex-end; }
.bubble { padding: 10px 14px; border-radius: 14px; background: #fff; border: 1px solid var(--line-soft); font-size: 13px; line-height: 1.75; box-shadow: var(--shadow-sm); white-space: pre-wrap; }
.msg.user .bubble { background: var(--brand-800); color: #fff; border-color: transparent; }
.time { font-size: 10px; color: var(--muted-2); margin-top: 4px; }
.typing { display: flex; gap: 4px; padding: 14px; }
.typing i { width: 6px; height: 6px; border-radius: 50%; background: var(--muted-2); animation: blink 1.2s infinite; }
.typing i:nth-child(2) { animation-delay: 0.15s; }
.typing i:nth-child(3) { animation-delay: 0.3s; }
@keyframes blink { 0%, 100% { opacity: 0.3; } 50% { opacity: 1; } }

.confirm-card { margin-top: 8px; border: 1px solid var(--line); border-radius: 14px; background: #fff; padding: 14px; width: 100%; }
.cc-head { font-size: 13px; font-weight: 700; margin-bottom: 10px; }
.cc-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 14px; }
.cc-grid .full { grid-column: 1 / -1; }
.cc-grid label { display: block; font-size: 10.5px; color: var(--muted); margin-bottom: 2px; }
.cc-grid b { font-size: 12.5px; font-weight: 600; }
.cc-grid b.tip { font-weight: 400; color: var(--brand-700); line-height: 1.6; }
.cc-actions { display: flex; gap: 8px; margin-top: 14px; }
.cc-note { margin-top: 12px; padding: 10px 12px; border-radius: 10px; background: #fdf3e4; color: #8f5a17; font-size: 12px; line-height: 1.6; display: flex; gap: 10px; align-items: center; justify-content: space-between; }
.cc-note .btn { flex: 0 0 auto; }
.created-card { display: flex; align-items: center; gap: 8px; margin-top: 8px; background: var(--brand-50); color: var(--brand-700); border-radius: 10px; padding: 9px 12px; font-size: 12.5px; }
.created-card .link { margin-left: auto; font-weight: 600; cursor: pointer; }

.quick { display: flex; gap: 8px; padding: 0 20px 10px; flex-wrap: wrap; }
.quick button { border: 1px solid var(--brand-100); background: var(--brand-50); color: var(--brand-700); border-radius: 999px; padding: 6px 12px; font-size: 12px; cursor: pointer; }
.quick button:hover { background: #e0efe8; }
.attachments { display: flex; gap: 8px; padding: 0 20px 8px; }
.att { width: 54px; height: 54px; position: relative; }
.att :deep(.auth-image) { height: 54px; border-radius: 8px; }
.att .x { position: absolute; top: -5px; right: -5px; width: 17px; height: 17px; border-radius: 50%; background: #fff; border: 1px solid var(--line); display: grid; place-items: center; font-size: 11px; cursor: pointer; color: var(--muted); }

.composer { display: flex; align-items: flex-end; gap: 8px; padding: 12px 16px; border-top: 1px solid var(--line-soft); background: #fff; }
.attach { width: 38px; height: 38px; border-radius: 10px; border: 1px solid var(--line); background: #fbfaf5; color: var(--muted); display: grid; place-items: center; cursor: pointer; flex: 0 0 auto; }
.composer textarea { flex: 1; resize: none; border: 1px solid var(--line); border-radius: 12px; padding: 10px 12px; font-size: 13px; line-height: 1.6; font-family: inherit; outline: none; max-height: 90px; }
.composer textarea:focus { border-color: var(--brand); }
.send { height: 38px; }
.steps { display: flex; align-items: center; gap: 6px; padding: 8px 16px 12px; background: #fff; flex-wrap: wrap; }
.steps .arrow { color: #cfc9ba; font-size: 11px; }

.insight { padding: 16px; overflow-y: auto; }
.block { padding: 12px 0; border-bottom: 1px dashed var(--line); }
.block:last-of-type { border-bottom: 0; }
.block label { display: block; font-size: 11.5px; color: var(--muted); margin-bottom: 7px; }
.complete { display: flex; align-items: center; gap: 12px; }
.ring-wrap { position: relative; width: 80px; height: 80px; flex: 0 0 auto; }
.ring-wrap svg { width: 80px; height: 80px; }
.ring-wrap b { position: absolute; inset: 0; display: grid; place-items: center; font-size: 17px; }
.missing { flex: 1; }
.suggestion { font-size: 12px; line-height: 1.7; color: var(--brand-700); background: var(--brand-50); padding: 9px 11px; border-radius: 10px; }
.knowledge { background: #f8f6ef; border-radius: 10px; padding: 9px 11px; margin-bottom: 6px; }
.knowledge b { font-size: 12px; }
.knowledge p { font-size: 11.5px; color: var(--muted); line-height: 1.6; margin-top: 3px; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.insight-foot { font-size: 10.5px; color: var(--muted-2); line-height: 1.6; padding-top: 10px; border-top: 1px solid var(--line-soft); }
@media (max-width: 1240px) {
  .chat-page { grid-template-columns: 190px minmax(0, 1fr); }
  .insight { display: none; }
}
</style>
