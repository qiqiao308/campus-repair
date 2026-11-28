<template>
  <div>
    <!-- Hero -->
    <section class="hero">
      <div class="hero-copy">
        <h1>设施小故障，我们来守护</h1>
        <p>在线报修 · 实时跟踪 · 智能协助</p>
        <div class="hero-actions">
          <button class="btn hero-btn" @click="$router.push('/repair/create')">
            <AppIcon name="edit" :size="16" /> 立即报修
          </button>
          <button class="btn hero-ghost" @click="$router.push('/agent')">
            <AppIcon name="sparkles" :size="16" /> 和小维说说
          </button>
        </div>
        <div class="hero-note">描述故障，小维帮你整理报修信息 · 平均 30 分钟响应</div>
      </div>
      <div class="hero-art">
        <svg viewBox="0 0 420 220" fill="none">
          <rect x="24" y="96" width="92" height="96" rx="8" fill="#FFFFFF" opacity=".14" />
          <rect x="38" y="112" width="18" height="16" rx="3" fill="#FFFFFF" opacity=".45" />
          <rect x="64" y="112" width="18" height="16" rx="3" fill="#FFFFFF" opacity=".25" />
          <rect x="38" y="138" width="18" height="16" rx="3" fill="#FFFFFF" opacity=".25" />
          <rect x="64" y="138" width="18" height="16" rx="3" fill="#FFFFFF" opacity=".45" />
          <rect x="132" y="52" width="128" height="140" rx="10" fill="#FFFFFF" opacity=".9" />
          <rect x="148" y="70" width="28" height="22" rx="4" fill="#16573F" opacity=".65" />
          <rect x="184" y="70" width="28" height="22" rx="4" fill="#16573F" opacity=".35" />
          <rect x="220" y="70" width="24" height="22" rx="4" fill="#16573F" opacity=".2" />
          <rect x="148" y="104" width="28" height="22" rx="4" fill="#16573F" opacity=".35" />
          <rect x="184" y="104" width="28" height="22" rx="4" fill="#16573F" opacity=".65" />
          <rect x="220" y="104" width="24" height="22" rx="4" fill="#16573F" opacity=".3" />
          <rect x="172" y="146" width="40" height="46" rx="5" fill="#1F7A5A" />
          <rect x="286" y="112" width="84" height="80" rx="8" fill="#FFFFFF" opacity=".16" />
          <circle cx="306" cy="132" r="8" fill="#FFFFFF" opacity=".45" />
          <circle cx="332" cy="132" r="8" fill="#FFFFFF" opacity=".25" />
          <circle cx="306" cy="158" r="8" fill="#FFFFFF" opacity=".25" />
          <circle cx="332" cy="158" r="8" fill="#FFFFFF" opacity=".45" />
          <circle cx="288" cy="38" r="12" fill="#E3A24B" opacity=".9" />
          <path d="M92 56v26" stroke="#FFFFFF" stroke-opacity=".5" stroke-width="3" stroke-linecap="round" />
          <circle cx="92" cy="48" r="7" fill="#FFFFFF" opacity=".7" />
          <path d="M30 190h380" stroke="#FFFFFF" stroke-opacity=".18" stroke-width="2" />
        </svg>
      </div>
    </section>

    <!-- Stats -->
    <div class="grid grid-4 mt-16">
      <StatCard label="全部工单" :value="summary.total" icon="clipboard" tone="green" hint="累计提交" />
      <StatCard label="处理中" :value="summary.processing" icon="wrench" tone="amber" hint="等待上门或维修中" />
      <StatCard label="待验收" :value="summary.pending_confirm" icon="check" tone="blue" hint="请确认维修结果" />
      <StatCard label="已完成" :value="summary.completed" icon="shield" tone="green" hint="服务已归档" />
    </div>

    <div class="home-grid mt-16">
      <div class="left-col">
        <div class="card">
          <div class="card-head">
            <div class="card-title">最近工单</div>
            <router-link to="/orders" class="more">查看全部 <AppIcon name="chevron" :size="13" /></router-link>
          </div>

          <div v-if="loading" class="empty">加载中…</div>
          <EmptyState v-else-if="!orders.length" icon="edit" title="还没有报修记录" text="遇到设施故障时，点「立即报修」描述一下即可">
            <button class="btn btn-primary btn-sm mt-12" @click="$router.push('/repair/create')">去报修</button>
          </EmptyState>
          <div v-else class="order-list">
            <div v-for="order in orders" :key="order.id" class="order-row" @click="$router.push(`/orders/${order.id}`)">
              <div class="icon-tile" :class="toneOf(order)">
                <AppIcon :name="iconOf(order)" :size="20" />
              </div>
              <div class="body">
                <div class="title">{{ order.building }} {{ order.room }} · {{ order.fault_category }}</div>
                <div class="desc">{{ order.fault_description }}</div>
                <div class="meta mono">{{ order.order_no }} · {{ formatDate(order.submit_time, false) }}</div>
              </div>
              <div class="right">
                <StatusTag :status="order.status" />
                <div class="progress-line">
                  <div class="progress"><i :style="{ width: `${order.progress}%` }" :class="barTone(order)"></i></div>
                  <span>{{ order.progress }}%</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="bottom-grid mt-16">
          <div class="card">
            <div class="card-title">服务承诺</div>
            <div class="promises">
              <div v-for="item in promises" :key="item.title" class="promise">
                <div class="promise-icon"><AppIcon :name="item.icon" :size="18" /></div>
                <div>
                  <b>{{ item.title }}</b>
                  <small>{{ item.text }}</small>
                </div>
              </div>
            </div>
          </div>
          <div class="card">
            <div class="card-title">维修响应数据</div>
            <div class="metrics">
              <div v-for="item in metrics" :key="item.label" class="metric">
                <b>{{ item.value }}<span>{{ item.unit }}</span></b>
                <small>{{ item.label }}</small>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="right-col">
        <div class="card">
          <div class="card-head">
            <div class="card-title">工单动态</div>
            <span class="small muted">实时</span>
          </div>
          <div class="activity">
            <div v-for="(item, index) in activities" :key="index" class="activity-item">
              <div class="time">{{ item.time }}</div>
              <div class="dot" :class="item.tone"></div>
              <div class="content">
                <div class="text">{{ item.text }}</div>
                <div class="sub mono">{{ item.orderNo }}</div>
              </div>
            </div>
            <div v-if="!activities.length" class="empty-tip">暂无动态</div>
          </div>
        </div>

        <div class="agent-card mt-16">
          <div class="agent-head">
            <div class="agent-icon"><AppIcon name="sparkles" :size="22" /></div>
            <div>
              <b>智能客服</b>
              <p>描述故障，小维帮你整理报修信息</p>
            </div>
          </div>
          <button class="btn agent-btn" @click="$router.push('/agent')">开始对话 <AppIcon name="arrow" :size="15" /></button>
          <div class="agent-foot">支持自然语言报修 · 工单查询 · 维修知识</div>
        </div>

        <div class="card mt-16">
          <div class="card-head">
            <div class="card-title">我的授权</div>
            <router-link to="/authorizations" class="more">管理</router-link>
          </div>
          <div class="small muted">客服发起代操作时，需要你在这里明确授权，授权仅对单次操作有效。</div>
          <div class="auth-count mt-12">
            <b>{{ pendingAuth }}</b>
            <span>项待你确认</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import http from '../../utils/request'
import { formatDate, formatTime } from '../../utils/format'
import { CATEGORY_ICONS, statusMeta } from '../../utils/enums'
import StatCard from '../../components/StatCard.vue'
import StatusTag from '../../components/StatusTag.vue'
import EmptyState from '../../components/EmptyState.vue'
import AppIcon from '../../components/AppIcon.vue'

const summary = ref({ total: 0, processing: 0, pending_confirm: 0, completed: 0 })
const orders = ref([])
const loading = ref(true)
const pendingAuth = ref(0)

const promises = [
  { icon: 'clock', title: '快速响应', text: '30 分钟内响应' },
  { icon: 'shield', title: '专业维修', text: '持证上岗' },
  { icon: 'check', title: '质量保障', text: '维修质保 30 天' },
  { icon: 'user', title: '用户至上', text: '满意为止' },
]

const metrics = [
  { label: '本周响应及时率', value: '98', unit: '%' },
  { label: '平均处理时长', value: '2.5', unit: '小时' },
  { label: '用户满意度', value: '96', unit: '%' },
]

const activities = computed(() =>
  orders.value.slice(0, 4).map((order) => {
    const meta = statusMeta(order.status)
    const time = order.status === 'completed' ? order.finish_time || order.submit_time : order.submit_time
    const textMap = {
      pending_review: `工单已提交，等待管理员审核`,
      pending_dispatch: `审核通过，正在安排维修人员`,
      pending_accept: `已指派维修人员，等待接单`,
      processing: `维修人员正在处理中`,
      pending_confirm: `维修完成，等待你验收`,
      completed: `工单已完成并归档`,
      rejected: `工单被驳回，请查看原因`,
      cancelled: `工单已取消`,
    }
    return {
      time: formatTime(time),
      text: `${order.building} ${order.fault_category}：${textMap[order.status] || meta.label}`,
      orderNo: order.order_no,
      tone: meta.tone,
    }
  }),
)

function iconOf(order) {
  return CATEGORY_ICONS[order.fault_category] || 'wrench'
}

function toneOf(order) {
  const tone = statusMeta(order.status).tone
  return tone === 'amber' ? 'amber' : tone === 'blue' ? 'blue' : 'green'
}

function barTone(order) {
  const tone = statusMeta(order.status).tone
  return tone === 'amber' ? 'amber' : tone === 'blue' ? 'blue' : ''
}

onMounted(async () => {
  try {
    const [summaryData, orderData, authData] = await Promise.all([
      http.get('/statistics/my-summary'),
      http.get('/repair-orders', { params: { size: 4 } }),
      http.get('/operation-requests/pending-count', { silent: true }).catch(() => ({ count: 0 })),
    ])
    summary.value = summaryData
    orders.value = orderData.items
    pendingAuth.value = authData.count
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.hero {
  position: relative;
  border-radius: 22px;
  background: linear-gradient(112deg, #16573f 0%, #0f4433 55%, #0c3a2c 100%);
  color: #fff;
  padding: 30px 34px;
  display: flex;
  align-items: center;
  overflow: hidden;
  box-shadow: 0 16px 40px rgba(14, 58, 43, 0.18);
}
.hero::after {
  content: ""; position: absolute; right: -80px; top: -120px; width: 360px; height: 360px;
  border-radius: 50%; background: radial-gradient(circle, rgba(111, 211, 165, 0.22), transparent 65%);
}
.hero-copy { position: relative; z-index: 1; }
.hero-copy h1 { font-size: 30px; letter-spacing: 0.5px; }
.hero-copy p { margin-top: 10px; color: rgba(255, 255, 255, 0.68); letter-spacing: 1.5px; font-size: 13.5px; }
.hero-actions { display: flex; gap: 10px; margin-top: 22px; }
.hero-btn { background: #fff; color: var(--brand-800); }
.hero-btn:hover { background: #f2fbf7; }
.hero-ghost { background: rgba(255, 255, 255, 0.1); color: #fff; border: 1px solid rgba(255, 255, 255, 0.22); }
.hero-note { margin-top: 16px; font-size: 12px; color: rgba(255, 255, 255, 0.5); }
.hero-art { margin-left: auto; width: 380px; max-width: 42%; position: relative; z-index: 1; }
.hero-art svg { width: 100%; }

.home-grid { display: grid; grid-template-columns: minmax(0, 1.55fr) minmax(0, 1fr); gap: 16px; }
.order-list { display: flex; flex-direction: column; }
.order-row {
  display: flex; align-items: center; gap: 14px;
  padding: 14px 6px; border-bottom: 1px solid var(--line-soft);
  cursor: pointer; border-radius: 10px; transition: background 0.15s;
}
.order-row:hover { background: #fbfaf5; }
.order-row:last-child { border-bottom: 0; }
.icon-tile { width: 44px; height: 44px; border-radius: 12px; display: grid; place-items: center; flex: 0 0 auto; }
.icon-tile.green { background: #e7f2ec; color: #1f7a5a; }
.icon-tile.amber { background: #fbf0df; color: #c07a25; }
.icon-tile.blue { background: #e9f0fa; color: #3f72b8; }
.order-row .body { flex: 1; min-width: 0; }
.order-row .title { font-size: 14px; font-weight: 600; }
.order-row .desc { font-size: 12.5px; color: var(--muted); margin-top: 3px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.order-row .meta { font-size: 11px; color: var(--muted-2); margin-top: 5px; }
.order-row .right { text-align: right; width: 132px; flex: 0 0 auto; }
.progress-line { display: flex; align-items: center; gap: 8px; margin-top: 8px; }
.progress-line .progress { flex: 1; }
.progress-line span { font-size: 10.5px; color: var(--muted); width: 30px; text-align: right; }
.more { font-size: 12.5px; color: var(--muted); display: inline-flex; align-items: center; gap: 2px; }
.more:hover { color: var(--brand); }

.activity { display: flex; flex-direction: column; gap: 2px; }
.activity-item { display: grid; grid-template-columns: 44px 10px 1fr; gap: 10px; align-items: flex-start; padding: 8px 0; }
.activity-item .time { font-size: 11px; color: var(--muted); padding-top: 2px; }
.activity-item .dot { width: 8px; height: 8px; border-radius: 50%; margin-top: 5px; background: var(--brand-500); box-shadow: 0 0 0 3px rgba(47, 155, 115, 0.12); }
.activity-item .dot.amber { background: #d98a35; box-shadow: 0 0 0 3px rgba(217, 138, 53, 0.12); }
.activity-item .dot.blue { background: #3f72b8; box-shadow: 0 0 0 3px rgba(63, 114, 184, 0.12); }
.activity-item .dot.red { background: #cf5049; box-shadow: 0 0 0 3px rgba(207, 80, 73, 0.12); }
.activity-item .text { font-size: 12.5px; line-height: 1.55; }
.activity-item .sub { font-size: 10.5px; color: var(--muted-2); margin-top: 2px; }
.empty-tip { font-size: 12px; color: var(--muted); padding: 12px 0; }

.agent-card {
  border-radius: 18px; padding: 20px;
  background: linear-gradient(120deg, #16573f, #0c3a2c);
  color: #fff; box-shadow: 0 12px 26px rgba(12, 58, 44, 0.18);
}
.agent-head { display: flex; gap: 12px; align-items: center; }
.agent-icon { width: 44px; height: 44px; border-radius: 13px; background: rgba(255, 255, 255, 0.12); display: grid; place-items: center; color: #9fe0c2; }
.agent-head b { font-size: 15px; }
.agent-head p { font-size: 12px; color: rgba(255, 255, 255, 0.62); margin-top: 4px; }
.agent-btn { width: 100%; margin-top: 16px; background: #fff; color: var(--brand-800); }
.agent-foot { margin-top: 10px; font-size: 11px; color: rgba(255, 255, 255, 0.45); text-align: center; }

.auth-count { display: flex; align-items: baseline; gap: 8px; }
.auth-count b { font-size: 30px; color: var(--brand-700); letter-spacing: -0.5px; }
.auth-count span { font-size: 12.5px; color: var(--muted); }

.bottom-grid { display: grid; grid-template-columns: 1.35fr 1fr; gap: 16px; }
.promises { display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; margin-top: 16px; }
.promise { display: flex; gap: 9px; align-items: center; }
.promise-icon { width: 34px; height: 34px; border-radius: 10px; background: var(--brand-50); color: var(--brand-700); display: grid; place-items: center; flex: 0 0 auto; }
.promise b { display: block; font-size: 12.5px; }
.promise small { display: block; font-size: 11px; color: var(--muted); margin-top: 2px; }
.metrics { display: flex; justify-content: space-between; margin-top: 22px; }
.metric b { font-size: 26px; font-weight: 700; color: var(--brand-700); letter-spacing: -0.6px; }
.metric b span { font-size: 12px; margin-left: 2px; color: var(--muted); font-weight: 500; }
.metric small { display: block; font-size: 11px; color: var(--muted); margin-top: 4px; }

@media (max-width: 1100px) {
  .home-grid { grid-template-columns: 1fr; }
  .bottom-grid { grid-template-columns: 1fr; }
  .hero-art { display: none; }
}
</style>
