import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const CLIENT_ROLES = ['student', 'repairer', 'support']

export function homeFor(role) {
  if (role === 'repairer') return '/workbench'
  if (role === 'support') return '/support'
  if (role === 'student') return '/home'
  // 未识别角色先落到 /home，由守卫统一拦截（管理员会被引导到登录页并给出提示），
  // 避免在 redirect 阶段直接回 /login 而丢失提示参数。
  return '/home'
}

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('../views/auth/LoginView.vue'),
    meta: { public: true, title: '登录' },
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('../views/auth/RegisterView.vue'),
    meta: { public: true, title: '注册' },
  },
  {
    path: '/',
    component: () => import('../layouts/AppShell.vue'),
    children: [
      { path: '', name: 'root', redirect: () => homeFor(useAuthStore().role) },
      {
        path: 'home',
        name: 'home',
        component: () => import('../views/student/HomeView.vue'),
        meta: { roles: ['student'], title: '首页' },
      },
      {
        path: 'repair/create',
        name: 'repair-create',
        component: () => import('../views/student/RepairCreateView.vue'),
        meta: { roles: ['student'], title: '提交报修' },
      },
      {
        path: 'orders',
        name: 'my-orders',
        component: () => import('../views/student/MyOrdersView.vue'),
        meta: { roles: ['student'], title: '我的工单' },
      },
      {
        path: 'orders/:id',
        name: 'order-detail',
        component: () => import('../views/common/OrderDetailView.vue'),
        meta: { title: '工单详情' },
      },
      {
        path: 'facilities',
        name: 'facilities',
        component: () => import('../views/common/FacilitiesView.vue'),
        meta: { roles: ['student', 'repairer'], title: '校园设施' },
      },
      {
        path: 'agent',
        name: 'agent',
        component: () => import('../views/common/AgentChatView.vue'),
        meta: { title: '智能客服' },
      },
      {
        path: 'authorizations',
        name: 'authorizations',
        component: () => import('../views/student/AuthorizationView.vue'),
        meta: { roles: ['student'], title: '授权管理' },
      },
      {
        path: 'notifications',
        name: 'notifications',
        component: () => import('../views/common/NotificationsView.vue'),
        meta: { title: '消息通知' },
      },
      {
        path: 'profile',
        name: 'profile',
        component: () => import('../views/common/ProfileView.vue'),
        meta: { title: '个人中心' },
      },
      {
        path: 'workbench',
        name: 'workbench',
        component: () => import('../views/repairer/WorkbenchView.vue'),
        meta: { roles: ['repairer'], title: '维修工作台' },
      },
      {
        path: 'tasks',
        name: 'tasks',
        component: () => import('../views/repairer/MyTasksView.vue'),
        meta: { roles: ['repairer'], title: '我的任务' },
      },
      {
        path: 'records',
        name: 'records',
        component: () => import('../views/repairer/RepairHistoryView.vue'),
        meta: { roles: ['repairer'], title: '维修记录' },
      },
      {
        path: 'support-chat',
        name: 'support-chat',
        component: () => import('../views/student/SupportChatView.vue'),
        meta: { roles: ['student'], title: '人工客服' },
      },
      {
        path: 'support',
        name: 'support',
        component: () => import('../views/support/SupportDeskView.vue'),
        meta: { roles: ['support'], title: '客服工作台' },
      },
      {
        path: 'operations',
        name: 'support-operations',
        component: () => import('../views/support/SupportOperationsView.vue'),
        meta: { roles: ['support'], title: '代客操作' },
      },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!auth.ready) await auth.bootstrap()

  if (to.meta.public) {
    // 只有客户端角色才自动跳回首页；管理员停留在登录页并提示切换
    if (auth.isLoggedIn && CLIENT_ROLES.includes(auth.role)) return homeFor(auth.role)
    return true
  }
  if (!auth.isLoggedIn) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (!CLIENT_ROLES.includes(auth.role)) {
    return { path: '/login', query: { denied: 'role' } }
  }
  if (to.meta.roles && !to.meta.roles.includes(auth.role)) {
    return homeFor(auth.role)
  }
  return true
})

router.afterEach((to) => {
  document.title = to.meta?.title ? `${to.meta.title} · 校园维养` : '校园维养'
})

export default router
