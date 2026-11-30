<template>
  <div class="auth-page">
    <div class="auth-visual">
      <div class="visual-head">
        <div class="brand-mark big"><AppIcon name="wrench" :size="26" /></div>
        <div>
          <div class="brand-name">校园维养</div>
          <div class="brand-sub">CAMPUS FACILITY CARE</div>
        </div>
      </div>

      <div class="visual-copy">
        <h1>设施小故障<br />我们来守护</h1>
        <p>在线报修 · 实时跟踪 · 智能协助</p>
      </div>

      <div class="visual-illustration">
        <svg viewBox="0 0 520 260" fill="none">
          <rect x="40" y="120" width="120" height="110" rx="10" fill="#14513D" />
          <rect x="58" y="138" width="26" height="22" rx="4" fill="#6FD3A5" opacity=".7" />
          <rect x="96" y="138" width="26" height="22" rx="4" fill="#6FD3A5" opacity=".4" />
          <rect x="58" y="172" width="26" height="22" rx="4" fill="#6FD3A5" opacity=".4" />
          <rect x="96" y="172" width="26" height="22" rx="4" fill="#6FD3A5" opacity=".7" />
          <rect x="186" y="74" width="150" height="156" rx="12" fill="#F4F1E7" />
          <rect x="204" y="96" width="34" height="28" rx="5" fill="#14513D" opacity=".85" />
          <rect x="250" y="96" width="34" height="28" rx="5" fill="#14513D" opacity=".55" />
          <rect x="296" y="96" width="22" height="28" rx="5" fill="#14513D" opacity=".3" />
          <rect x="204" y="140" width="34" height="28" rx="5" fill="#14513D" opacity=".55" />
          <rect x="250" y="140" width="34" height="28" rx="5" fill="#14513D" opacity=".85" />
          <rect x="296" y="140" width="22" height="28" rx="5" fill="#14513D" opacity=".4" />
          <rect x="238" y="188" width="42" height="42" rx="6" fill="#1F7A5A" />
          <rect x="362" y="140" width="98" height="90" rx="10" fill="#104735" />
          <circle cx="380" cy="164" r="10" fill="#8FE0BC" opacity=".6" />
          <circle cx="410" cy="164" r="10" fill="#8FE0BC" opacity=".35" />
          <circle cx="384" cy="194" r="10" fill="#8FE0BC" opacity=".35" />
          <circle cx="414" cy="194" r="10" fill="#8FE0BC" opacity=".6" />
          <circle cx="330" cy="60" r="16" fill="#D98A35" opacity=".85" />
          <path d="M120 60v34" stroke="#8FE0BC" stroke-width="3" stroke-linecap="round" />
          <circle cx="120" cy="52" r="8" fill="#8FE0BC" />
          <path d="M60 100h400" stroke="#ffffff" stroke-opacity=".1" stroke-width="2" />
        </svg>
      </div>

      <div class="visual-stats">
        <div><b>30<span>分钟</span></b><small>平均响应</small></div>
        <div><b>98<span>%</span></b><small>及时处理率</small></div>
        <div><b>4.9<span>分</span></b><small>服务满意度</small></div>
      </div>
    </div>

    <div class="auth-panel">
      <div class="form-wrap">
        <div class="form-head">
          <h2>欢迎回来</h2>
          <p>登录后可提交报修、跟踪进度、使用智能客服</p>
        </div>

        <el-form :model="form" label-position="top" @submit.prevent>
          <el-form-item label="账号">
            <el-input v-model="form.username" size="large" placeholder="学号 / 工号" autocomplete="username" />
          </el-form-item>
          <el-form-item label="密码">
            <el-input
              v-model="form.password"
              type="password"
              size="large"
              show-password
              placeholder="请输入登录密码"
              autocomplete="current-password"
              @keyup.enter="submit"
            />
          </el-form-item>
          <div v-if="error" class="notice red mt-4">{{ error }}</div>
          <button class="btn btn-primary btn-block mt-16" :disabled="loading" @click="submit">
            {{ loading ? '登录中…' : '登录' }}
            <AppIcon v-if="!loading" name="arrow" :size="16" />
          </button>
        </el-form>

        <div class="divider"><span>演示账号</span></div>
        <div class="demo-grid">
          <button v-for="account in demoAccounts" :key="account.username" class="demo" @click="fill(account)">
            <span class="role">{{ account.label }}</span>
            <span class="user">{{ account.username }}</span>
          </button>
        </div>
        <div class="small muted mt-8">统一演示密码：{{ demoPassword }}</div>

        <div class="form-foot">
          还没有账号？<router-link to="/register">学生注册</router-link>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../../stores/auth'
import { homeFor } from '../../router'
import AppIcon from '../../components/AppIcon.vue'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const form = reactive({ username: '', password: '' })
const loading = ref(false)
const error = ref(
  route.query.denied === 'role'
    ? '当前浏览器已以管理员身份登录，客户端不支持管理员账号。请前往管理后台（http://localhost:5174），或在下方登录学生 / 维修人员 / 客服账号。'
    : '',
)
const demoPassword = '123456'
const demoAccounts = [
  { label: '学生', username: 'student', password: demoPassword },
  { label: '维修人员', username: 'repairer1', password: demoPassword },
  { label: '客服', username: 'support1', password: demoPassword },
]

function fill(account) {
  form.username = account.username
  form.password = account.password
  error.value = ''
}

async function submit() {
  if (!form.username || !form.password) {
    error.value = '请输入账号与密码'
    return
  }
  loading.value = true
  error.value = ''
  try {
    const user = await auth.login(form.username, form.password)
    if (user.role === 'admin') {
      await auth.logout()
      error.value = '管理员请使用管理员后台登录（http://localhost:5174）'
      return
    }
    ElMessage.success(`欢迎回来，${user.real_name}`)
    const redirect = route.query.redirect
    router.replace(redirect && redirect !== '/login' ? String(redirect) : homeFor(user.role))
  } catch (err) {
    error.value = err.message || '登录失败'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-page { min-height: 100vh; display: grid; grid-template-columns: 1.05fr 0.95fr; background: var(--bg); }
.auth-visual {
  position: relative;
  background: linear-gradient(160deg, #104735 0%, #08251c 100%);
  color: #fff;
  padding: 42px 48px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.auth-visual::before {
  content: ""; position: absolute; inset: 0;
  background: radial-gradient(520px 320px at 80% 0%, rgba(111, 211, 165, 0.18), transparent 65%);
}
.visual-head { display: flex; align-items: center; gap: 13px; position: relative; }
.brand-mark.big { width: 48px; height: 48px; border-radius: 14px; background: rgba(255,255,255,.1); border: 1px solid rgba(255,255,255,.16); color: #9fe0c2; display: grid; place-items: center; }
.brand-name { font-size: 19px; font-weight: 700; letter-spacing: 1.2px; }
.brand-sub { font-size: 9.5px; letter-spacing: 2.4px; color: rgba(255,255,255,.45); margin-top: 4px; }
.visual-copy { margin-top: 54px; position: relative; }
.visual-copy h1 { font-size: 42px; line-height: 1.25; letter-spacing: 1px; }
.visual-copy p { margin-top: 16px; color: rgba(255,255,255,.62); letter-spacing: 2px; font-size: 14px; }
.visual-illustration { flex: 1; display: flex; align-items: center; justify-content: center; position: relative; }
.visual-illustration svg { width: 100%; max-width: 520px; }
.visual-stats { display: flex; gap: 40px; position: relative; }
.visual-stats b { font-size: 26px; font-weight: 700; color: #9fe0c2; }
.visual-stats b span { font-size: 12px; margin-left: 2px; color: rgba(255,255,255,.55); }
.visual-stats small { display: block; font-size: 12px; color: rgba(255,255,255,.5); margin-top: 3px; }

.auth-panel { display: flex; align-items: center; justify-content: center; padding: 40px 24px; background: var(--bg); }
.form-wrap { width: 100%; max-width: 400px; background: var(--card); border: 1px solid var(--line); border-radius: 22px; padding: 34px 32px 28px; box-shadow: var(--shadow); }
.form-head h2 { font-size: 26px; letter-spacing: -0.5px; }
.form-head p { color: var(--muted); font-size: 13px; margin: 8px 0 22px; }
.divider { display: flex; align-items: center; gap: 12px; color: var(--muted-2); font-size: 11px; margin: 22px 0 12px; }
.divider::before, .divider::after { content: ""; height: 1px; flex: 1; background: var(--line); }
.demo-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
.demo { border: 1px solid var(--line); background: #fbfaf5; border-radius: 10px; padding: 9px 6px; cursor: pointer; text-align: left; transition: 0.15s; }
.demo:hover { border-color: var(--brand); background: var(--brand-50); }
.demo .role { display: block; font-size: 11px; color: var(--muted); }
.demo .user { display: block; font-size: 12.5px; font-weight: 600; margin-top: 2px; }
.form-foot { text-align: center; font-size: 13px; color: var(--muted); margin-top: 22px; }
@media (max-width: 980px) {
  .auth-page { grid-template-columns: 1fr; }
  .auth-visual { display: none; }
}
</style>
