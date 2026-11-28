<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand-block">
        <div class="brand-mark"><AppIcon name="wrench" :size="20" /></div>
        <div class="brand-text">
          <div class="brand-name">校园维养</div>
          <div class="brand-sub">{{ subtitle }}</div>
        </div>
      </div>

      <nav class="side-nav">
        <div v-for="group in navGroups" :key="group.label">
          <div v-if="group.label" class="nav-group-label">{{ group.label }}</div>
          <router-link
            v-for="item in group.items"
            :key="item.to"
            :to="item.to"
            class="nav-item"
            :class="{ active: isActive(item.to) }"
          >
            <AppIcon :name="item.icon" :size="18" />
            <span class="label">{{ item.label }}</span>
            <span v-if="item.badge" class="badge">{{ item.badge }}</span>
          </router-link>
        </div>
      </nav>

      <div class="side-footer">
        <div class="avatar sm">{{ auth.initials }}</div>
        <div>
          <div class="name">{{ auth.displayName }}</div>
          <div class="role">{{ roleLabel }}</div>
        </div>
        <span class="logout" title="退出登录" @click="logout">
          <AppIcon name="logout" :size="16" />
        </span>
      </div>
    </aside>

    <div class="main">
      <header class="topbar">
        <div class="greet">
          {{ greeting }}
          <small v-if="roleHint">{{ roleHint }}</small>
        </div>
        <div class="spacer"></div>

        <div v-if="auth.role !== 'support'" class="search-box">
          <AppIcon name="search" :size="15" />
          <input v-model="keyword" :placeholder="searchHint" @keyup.enter="doSearch" />
        </div>

        <NotificationBell />

        <el-dropdown trigger="click" @command="onCommand">
          <div class="avatar" style="cursor: pointer">{{ auth.initials }}</div>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="profile">个人中心</el-dropdown-item>
              <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </header>

      <main class="page">
        <div class="page-inner">
          <router-view />
        </div>
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { useAuthStore } from '../stores/auth'
import { ROLE_LABELS } from '../utils/enums'
import http from '../utils/request'
import AppIcon from '../components/AppIcon.vue'
import NotificationBell from '../components/NotificationBell.vue'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()
const keyword = ref('')
const pendingAuth = ref(0)

const roleLabel = computed(() => ROLE_LABELS[auth.role] || '用户')

const subtitle = computed(() => {
  if (auth.role === 'repairer') return '维修人员端'
  if (auth.role === 'support') return '客服工作台'
  return 'CAMPUS SERVICE'
})

const greeting = computed(() => {
  const hour = new Date().getHours()
  const prefix = hour < 6 ? '凌晨好' : hour < 11 ? '早上好' : hour < 14 ? '中午好' : hour < 18 ? '下午好' : '晚上好'
  if (auth.role === 'repairer') return `${auth.displayName}师傅，今天辛苦了`
  return `${prefix}，${auth.displayName}`
})

const roleHint = computed(() => {
  if (auth.role === 'student') return '有问题随时找小维，报修进度一目了然'
  if (auth.role === 'repairer') return '待接单任务请及时处理'
  if (auth.role === 'support') return '客户咨询与代客授权都在这里'
  return ''
})

const searchHint = computed(() => (auth.role === 'repairer' ? '搜索工单号 / 楼栋 / 故障' : '搜索工单号 / 楼栋'))

const navGroups = computed(() => {
  if (auth.role === 'repairer') {
    return [
      {
        label: '',
        items: [
          { label: '工作台', icon: 'dashboard', to: '/workbench' },
          { label: '我的任务', icon: 'list', to: '/tasks' },
          { label: '维修记录', icon: 'history', to: '/records' },
          { label: '校园设施', icon: 'building', to: '/facilities' },
          { label: '智能客服', icon: 'sparkles', to: '/agent' },
        ],
      },
    ]
  }
  if (auth.role === 'support') {
    return [
      {
        label: '',
        items: [
          { label: '客服工作台', icon: 'headset', to: '/support' },
          { label: '代客操作', icon: 'shield', to: '/operations' },
          { label: '智能客服', icon: 'sparkles', to: '/agent' },
        ],
      },
    ]
  }
  return [
    {
      label: '',
      items: [
        { label: '首页', icon: 'home', to: '/home' },
        { label: '提交报修', icon: 'edit', to: '/repair/create' },
        { label: '我的工单', icon: 'list', to: '/orders' },
        { label: '校园设施', icon: 'building', to: '/facilities' },
        { label: '智能客服', icon: 'sparkles', to: '/agent' },
      ],
    },
    {
      label: '安全与记录',
      items: [
        { label: '授权管理', icon: 'shield', to: '/authorizations', badge: pendingAuth.value || '' },
      ],
    },
  ]
})

function isActive(to) {
  if (to === '/orders') return route.path === '/orders' || route.path.startsWith('/orders/')
  return route.path === to || route.path.startsWith(`${to}/`)
}

function doSearch() {
  if (!keyword.value.trim()) return
  if (auth.role === 'repairer') {
    router.push({ path: '/tasks', query: { keyword: keyword.value.trim() } })
  } else {
    router.push({ path: '/orders', query: { keyword: keyword.value.trim() } })
  }
}

async function loadBadge() {
  if (auth.role !== 'student') return
  try {
    const data = await http.get('/operation-requests/pending-count', { silent: true })
    pendingAuth.value = data.count
  } catch {
    pendingAuth.value = 0
  }
}

async function logout() {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '提示', { type: 'warning', confirmButtonText: '退出', cancelButtonText: '取消' })
  } catch {
    return
  }
  await auth.logout()
  router.replace('/login')
}

function onCommand(command) {
  if (command === 'profile') router.push('/profile')
  if (command === 'logout') logout()
}

onMounted(loadBadge)
</script>
