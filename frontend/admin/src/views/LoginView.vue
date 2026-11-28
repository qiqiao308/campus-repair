<template>
  <div class="login-page">
    <div class="panel">
      <div class="brand">
        <div class="brand-mark"><AppIcon name="wrench" :size="22" /></div>
        <div>
          <div class="brand-name">校园维养</div>
          <div class="brand-sub">ADMIN CONSOLE</div>
        </div>
      </div>

      <h2>管理后台登录</h2>
      <p class="sub">审核工单、派单调度、设施与人员管理、代客授权审计</p>

      <el-form :model="form" label-position="top" class="mt-20">
        <el-form-item label="管理员账号">
          <el-input v-model="form.username" size="large" placeholder="请输入管理员账号" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.password" type="password" size="large" show-password placeholder="请输入密码" @keyup.enter="submit" />
        </el-form-item>
        <div v-if="error" class="notice red mt-4">{{ error }}</div>
        <button class="btn btn-primary btn-block mt-16" :disabled="loading" @click="submit">
          {{ loading ? '登录中…' : '进入后台' }}
        </button>
      </el-form>

      <div class="demo">
        <span>演示账号</span>
        <button @click="fill">admin / {{ password }}</button>
      </div>

      <div class="foot">学生与维修人员请前往客户端 <a href="http://localhost:5173" target="_blank">localhost:5173</a></div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../stores/auth'
import AppIcon from '../components/AppIcon.vue'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()
const form = reactive({ username: 'admin', password: '' })
const loading = ref(false)
const password = '123456'
const error = ref(route.query.denied ? '该账号无管理员权限，请使用管理员账号登录' : '')

function fill() {
  form.username = 'admin'
  form.password = password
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
    if (user.role !== 'admin') {
      await auth.logout()
      error.value = '该账号不是管理员，请前往客户端登录'
      return
    }
    ElMessage.success(`欢迎回来，${user.real_name}`)
    router.replace(String(route.query.redirect || '/dashboard'))
  } catch (err) {
    error.value = err.message || '登录失败'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh; display: grid; place-items: center;
  background:
    radial-gradient(700px 420px at 15% 10%, rgba(31, 122, 90, 0.10), transparent 65%),
    radial-gradient(600px 380px at 85% 90%, rgba(217, 138, 53, 0.08), transparent 65%),
    var(--bg);
  padding: 30px;
}
.panel {
  width: 100%; max-width: 430px; background: var(--card);
  border: 1px solid var(--line); border-radius: 22px;
  padding: 34px 32px 26px; box-shadow: var(--shadow-lg);
}
.brand { display: flex; align-items: center; gap: 12px; margin-bottom: 26px; }
.brand-mark { width: 46px; height: 46px; border-radius: 13px; background: var(--brand-800); color: #9fe0c2; display: grid; place-items: center; }
.brand-name { font-size: 18px; font-weight: 700; letter-spacing: 1px; }
.brand-sub { font-size: 9px; letter-spacing: 2.6px; color: var(--muted); margin-top: 3px; }
h2 { font-size: 24px; letter-spacing: -0.4px; }
.sub { color: var(--muted); font-size: 12.5px; margin-top: 7px; line-height: 1.6; }
.demo { margin-top: 22px; padding-top: 16px; border-top: 1px dashed var(--line); display: flex; align-items: center; gap: 10px; font-size: 12px; color: var(--muted); }
.demo button { border: 1px solid var(--line); background: #fbfaf5; border-radius: 8px; padding: 6px 10px; font-size: 12px; cursor: pointer; }
.foot { margin-top: 14px; font-size: 11.5px; color: var(--muted-2); text-align: center; }
</style>
