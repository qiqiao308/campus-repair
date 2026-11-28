<template>
  <div class="register-page">
    <div class="panel">
      <router-link to="/login" class="back"><AppIcon name="chevron" :size="14" style="transform: rotate(180deg)" /> 返回登录</router-link>
      <div class="head">
        <div class="brand-mark"><AppIcon name="wrench" :size="20" /></div>
        <div>
          <h2>学生注册</h2>
          <p>注册后即可在线报修、跟踪进度</p>
        </div>
      </div>

      <el-form :model="form" label-position="top">
        <div class="form-grid">
          <div class="field">
            <label>账号</label>
            <el-input v-model="form.username" placeholder="4-20 位字母、数字或下划线" />
          </div>
          <div class="field">
            <label>真实姓名</label>
            <el-input v-model="form.real_name" placeholder="用于维修人员联系" />
          </div>
          <div class="field">
            <label>手机号</label>
            <el-input v-model="form.phone" placeholder="11 位手机号（选填）" />
          </div>
          <div class="field">
            <label>密码</label>
            <el-input v-model="form.password" type="password" show-password placeholder="至少 6 位" />
          </div>
          <div class="field full">
            <label>确认密码</label>
            <el-input v-model="form.confirm" type="password" show-password placeholder="再次输入密码" />
          </div>
        </div>

        <div v-if="error" class="notice red mt-16">{{ error }}</div>
        <button class="btn btn-primary btn-block mt-20" :disabled="loading" @click.prevent="submit">
          {{ loading ? '注册中…' : '注册并登录' }}
        </button>
        <p class="agreement">注册即表示同意遵守校园设施报修管理相关规定</p>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../../stores/auth'
import AppIcon from '../../components/AppIcon.vue'

const auth = useAuthStore()
const router = useRouter()
const loading = ref(false)
const error = ref('')
const form = reactive({ username: '', real_name: '', phone: '', password: '', confirm: '' })

async function submit() {
  error.value = ''
  if (!form.username || !form.real_name || !form.password) {
    error.value = '请填写账号、姓名与密码'
    return
  }
  if (!/^[A-Za-z0-9_]{4,20}$/.test(form.username)) {
    error.value = '账号需为 4-20 位字母、数字或下划线'
    return
  }
  if (form.password.length < 6) {
    error.value = '密码至少 6 位'
    return
  }
  if (form.password !== form.confirm) {
    error.value = '两次输入的密码不一致'
    return
  }
  if (form.phone && !/^1[3-9]\d{9}$/.test(form.phone)) {
    error.value = '请输入正确的手机号'
    return
  }
  loading.value = true
  try {
    await auth.register({
      username: form.username,
      password: form.password,
      real_name: form.real_name,
      phone: form.phone || null,
    })
    ElMessage.success('注册成功，已自动登录')
    router.replace('/home')
  } catch (err) {
    error.value = err.message || '注册失败'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.register-page { min-height: 100vh; display: grid; place-items: center; padding: 40px 20px; background: var(--bg); }
.panel { width: 100%; max-width: 520px; background: var(--card); border: 1px solid var(--line); border-radius: 22px; padding: 32px; box-shadow: var(--shadow); }
.back { display: inline-flex; align-items: center; gap: 4px; font-size: 12.5px; color: var(--muted); margin-bottom: 18px; }
.head { display: flex; gap: 14px; align-items: center; margin-bottom: 24px; }
.brand-mark { width: 44px; height: 44px; border-radius: 13px; background: var(--brand-800); color: #9fe0c2; display: grid; place-items: center; }
.head h2 { font-size: 24px; }
.head p { color: var(--muted); font-size: 13px; margin-top: 4px; }
.agreement { text-align: center; font-size: 11.5px; color: var(--muted-2); margin-top: 14px; }
</style>
