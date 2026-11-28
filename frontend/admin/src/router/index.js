import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('../views/LoginView.vue'),
    meta: { public: true, title: '管理员登录' },
  },
  {
    path: '/',
    component: () => import('../layouts/AdminShell.vue'),
    children: [
      { path: '', redirect: '/dashboard' },
      {
        path: 'dashboard',
        name: 'dashboard',
        component: () => import('../views/DashboardView.vue'),
        meta: { title: '数据概览' },
      },
      {
        path: 'orders',
        name: 'orders',
        component: () => import('../views/OrdersView.vue'),
        meta: { title: '工单管理' },
      },
      {
        path: 'review',
        name: 'review',
        component: () => import('../views/ReviewView.vue'),
        meta: { title: '审核派单' },
      },
      {
        path: 'facilities',
        name: 'facilities',
        component: () => import('../views/FacilitiesView.vue'),
        meta: { title: '校园设施' },
      },
      {
        path: 'buildings',
        name: 'buildings',
        component: () => import('../views/BuildingsView.vue'),
        meta: { title: '位置管理' },
      },
      {
        path: 'users',
        name: 'users',
        component: () => import('../views/UsersView.vue'),
        meta: { title: '用户管理' },
      },
      {
        path: 'staff',
        name: 'staff',
        component: () => import('../views/StaffView.vue'),
        meta: { title: '维修人员' },
      },
      {
        path: 'support-ops',
        name: 'support-ops',
        component: () => import('../views/SupportOpsView.vue'),
        meta: { title: '客服与授权' },
      },
      {
        path: 'complaints',
        name: 'complaints',
        component: () => import('../views/ComplaintsView.vue'),
        meta: { title: '投诉处理' },
      },
      {
        path: 'statistics',
        name: 'statistics',
        component: () => import('../views/StatisticsView.vue'),
        meta: { title: '统计分析' },
      },
      {
        path: 'logs',
        name: 'logs',
        component: () => import('../views/LogsView.vue'),
        meta: { title: '操作日志' },
      },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/dashboard' },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!auth.ready) await auth.bootstrap()

  if (to.meta.public) {
    if (auth.isLoggedIn && auth.role === 'admin') return '/dashboard'
    return true
  }
  if (!auth.isLoggedIn) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (auth.role !== 'admin') {
    auth.clear()
    return { path: '/login', query: { denied: '1' } }
  }
  return true
})

router.afterEach((to) => {
  document.title = to.meta?.title ? `${to.meta.title} · 校园维养管理后台` : '校园维养管理后台'
})

export default router
