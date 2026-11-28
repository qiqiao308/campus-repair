<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand-block">
        <div class="brand-mark"><AppIcon name="wrench" :size="20" /></div>
        <div class="brand-text">
          <div class="brand-name">校园维养</div>
          <div class="brand-sub">Admin Console</div>
        </div>
      </div>

      <nav class="side-nav">
        <router-link
          v-for="item in nav"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          :class="{ active: isActive(item.to) }"
        >
          <AppIcon :name="item.icon" :size="18" />
          <span class="label">{{ item.label }}</span>
          <span v-if="item.badge" class="badge">{{ item.badge }}</span>
        </router-link>
      </nav>

      <div class="side-footer">
        <div class="avatar sm">{{ auth.initials }}</div>
        <div>
          <div class="name">{{ auth.displayName }}</div>
          <div class="role">超级管理员</div>
        </div>
        <span class="logout" title="退出登录" @click="logout"><AppIcon name="logout" :size="16" /></span>
      </div>
    </aside>

    <div class="main">
      <header class="topbar">
        <div>
          <div class="page-title">{{ route.meta.title }}</div>
          <div class="crumb"><span>首页</span><span>/</span><b>{{ route.meta.title }}</b></div>
        </div>
        <div class="spacer"></div>
        <el-select v-model="month" style="width: 128px" size="default">
          <el-option label="本月" value="month" />
          <el-option label="近 30 天" value="30d" />
          <el-option label="本季度" value="quarter" />
        </el-select>
        <div class="search-box">
          <AppIcon name="search" :size="15" />
          <input v-model="keyword" placeholder="搜索工单号 / 报修人" @keyup.enter="doSearch" />
        </div>
        <NotificationBell />
        <el-dropdown trigger="click" @command="onCommand">
          <div class="avatar" style="cursor: pointer">{{ auth.initials }}</div>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="logs">操作日志</el-dropdown-item>
              <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </header>

      <main class="page">
        <div class="page-inner"><router-view /></div>
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { useAuthStore } from '../stores/auth'
import AppIcon from '../components/AppIcon.vue'
import NotificationBell from '../components/NotificationBell.vue'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const keyword = ref('')
const month = ref('month')

const nav = [
  { label: '数据概览', icon: 'dashboard', to: '/dashboard' },
  { label: '工单管理', icon: 'clipboard', to: '/orders' },
  { label: '审核派单', icon: 'check', to: '/review' },
  { label: '校园设施', icon: 'building', to: '/facilities' },
  { label: '位置管理', icon: 'pin', to: '/buildings' },
  { label: '用户管理', icon: 'users', to: '/users' },
  { label: '维修人员', icon: 'wrench', to: '/staff' },
  { label: '客服与授权', icon: 'shield', to: '/support-ops' },
  { label: '投诉处理', icon: 'alert', to: '/complaints' },
  { label: '统计分析', icon: 'chart', to: '/statistics' },
  { label: '操作日志', icon: 'history', to: '/logs' },
]

function isActive(to) {
  return route.path === to
}

function doSearch() {
  if (!keyword.value.trim()) return
  router.push({ path: '/orders', query: { keyword: keyword.value.trim() } })
}

async function logout() {
  try {
    await ElMessageBox.confirm('确定退出管理后台吗？', '提示', { type: 'warning' })
  } catch {
    return
  }
  await auth.logout()
  router.replace('/login')
}

function onCommand(command) {
  if (command === 'logs') router.push('/logs')
  if (command === 'logout') logout()
}
</script>

<style scoped>
.page-title { font-size: 17px; font-weight: 700; }
.crumb { display: flex; gap: 6px; font-size: 12px; color: var(--muted); margin-top: 3px; }
.crumb b { color: var(--ink-2); font-weight: 500; }
</style>
